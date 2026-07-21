# 执行流程

本文件描述骨架的四条核心执行主线。

## 1. 应用启动流程

### Web 服务（wsgi.py）

```
gunicorn -k gevent wsgi:app
  → wsgi.py: gevent.monkey.patch_all()          # 协程打补丁（须最先执行）
  → load_dotenv(ENV_FILE)                        # 加载 .env.dev / .env.dev_docker
  → create_app()                                 # 应用工厂
       ├─ app.config.from_object(get_config())   # 按 FLASK_ENV 选 Dev/Prod 配置
       ├─ setup_logging(app)                      # 配置全局日志
       ├─ _init_extensions(app)
       │    ├─ db.init_app(app)                   # SQLAlchemy
       │    ├─ jwt.init_app(app)                  # JWT
       │    ├─ Swagger(app, template=...)         # flasgger + Bearer 定义
       │    ├─ JWT_ACCESS_TOKEN_EXPIRES → timedelta
       │    └─ init_celery(app)                   # 绑定 Celery 上下文
       ├─ _register_jwt_callbacks()               # 黑名单/401 统一响应
       ├─ _register_error_handlers(app)           # 404/500/ValueError
       ├─ register_blueprints(app)                # 注册 C端/B端蓝图
       └─ import app.models                        # 触发表注册
  → app 就绪，监听 0.0.0.0:5000
```

### Celery Worker（celery_worker.py）

```
celery -A celery_worker.celery worker -P gevent
  → (可选) gevent monkey.patch_all()             # CELERY_POOL=gevent 时
  → load_dotenv(ENV_FILE)
  → create_app()                                 # 复用同一工厂，内部 init_celery(app)
  → flask_app.app_context().push()               # 推入应用上下文
  → import app.tasks.email_tasks                 # 确保任务注册到 celery
  → worker 就绪，从 RabbitMQ 消费任务
```

## 2. 请求处理流程

以 `POST /api/auth/register` 为例：

```
HTTP Request
  → Nginx（location /api/ 反向代理到 app:5000，附加 CORS 头）
  → Flask 蓝图匹配 auth_bp.register()
  → validate_register(request.get_json())        # schema 层：格式/必填校验
       └─ 失败 → raise ValueError → errorhandler → {code:400, msg, data:null}
  → AuthService.register(email, password, code, nickname)   # service 层：业务逻辑
       ├─ _verify_code()  从 Redis 校验验证码
       ├─ User(...).set_password(); db.session.commit()     # model 层：落库
       └─ _issue_token()  签发 JWT
  → success(data, msg='注册成功')                 # 统一响应 {code:0, msg, data}
  → HTTP Response
```

关键规则：
- **路由层**只做参数校验（调用 schema）与响应封装（调用 `success`），不写业务逻辑。
- **服务层**为无状态 `staticmethod`，通过 import 使用 `db` / `redis_client` / models。
- **校验失败**统一以 `ValueError` 抛出，由 `_register_error_handlers` 转 400，无需在路由里 try/except。

## 3. 异步任务流程

以注册时发送验证码邮件为例：

```
AuthService.send_code(email)
  → redis 写入 verify_code:{email}(TTL 300) + verify_code_lock:{email}(TTL 60)
  → send_verification_email.delay(email, code)   # 投递到 broker
       → RabbitMQ 队列
       → Celery Worker 取出任务
       → ContextTask.__call__ 包裹 app_context()  # 任务内可访问 config
            ├─ send_verification_email() 执行 SMTP 发送
            │    └─ 失败 → self.retry(max_retries=3, 指数退避)
            └─ finally: db.session.remove()        # 释放连接，防泄漏
       → 结果写入 Redis(result backend, db1)
```

## 4. JWT 鉴权流程

```
登录成功 → create_access_token(identity=str(id),
                                additional_claims={'subject_type': USER/ADMIN})
                                                      # 单令牌，身份写入 claim

后续请求携带 Authorization: Bearer <token>
  → @login_required / @admin_required
       ├─ verify_jwt_in_request()                     # 校验签名/过期
       │     └─ token_in_blocklist_loader → is_jti_blocklisted(jti)
       │            → Redis 命中 or DB 兜底 → 已注销则 401
       ├─ claims['subject_type'] 是否匹配
       │     └─ 不匹配 → error(403, '需要用户/管理员身份')
       └─ 通过 → 执行视图

登出 → AuthService.logout(get_jwt())
       → add_jti_to_blocklist(jti, subject_type, ttl=令牌剩余有效期)
            → 写 TokenBlocklist 表 + 写 Redis(带 TTL)
```

401/403 说明：
- **401**：缺失/无效/过期/已注销令牌，由 JWT 回调统一返回 `{code:401,...}`。
- **403**：令牌有效但身份不符（如 C 端令牌调用 B 端接口），由装饰器返回。
