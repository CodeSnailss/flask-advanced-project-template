# 函数与模块作用速查

按文件逐一说明每个函数/类的职责、入参与返回。

## 入口文件

### `wsgi.py`
- 顶部 `gevent.monkey.patch_all()`：协程打补丁，必须在导入其他库前执行。
- `load_dotenv(ENV_FILE)`：加载环境变量文件（默认 `.env.dev`）。
- `app = create_app()`：暴露给 gunicorn 的 WSGI 应用对象。

### `celery_worker.py`
- 按 `CELERY_POOL` 决定是否 gevent 打补丁。
- `create_app()` + `app_context().push()`：让任务运行在应用上下文中。
- `import app.tasks.email_tasks`：确保任务注册到 celery 实例。
- 暴露 `celery`（供 `celery -A celery_worker.celery` 使用）。

## `app/__init__.py` — 应用工厂

- `create_app(config_class=None)`：创建并装配 Flask app，返回 app 实例。
- `_init_extensions(app)`：初始化 db / jwt / Swagger，转换 JWT 过期配置为 `timedelta`，调用 `init_celery`。
- `_register_jwt_callbacks()`：注册 JWT 回调 —— 黑名单校验 `token_in_blocklist_loader`，以及 expired/invalid/unauthorized/revoked 四类统一返回 `{code:401}`。
- `_register_error_handlers(app)`：注册 404 / 500 / `ValueError`(→400) 的统一 JSON 响应。
- `SWAGGER_TEMPLATE`：声明 Bearer 鉴权，便于在 `/apidocs` 填写 JWT 调试。

## `app/config.py` — 配置

- `Config`：基础配置类，从环境变量读取 DB / JWT / Redis / Celery / SMTP / 验证码 / 日志 配置，提供默认值。
- `DevConfig` / `ProdConfig`：开发/生产子类（DEBUG、日志级别差异）。
- `get_config()`：按 `FLASK_ENV` 返回对应配置类，默认 Dev。

## `app/extensions.py` — 扩展单例

- `db`：`SQLAlchemy(expire_on_commit=False)`，避免提交后属性过期。
- `jwt`：`JWTManager()`。
- `redis_client`：`redis.Redis.from_url(REDIS_URL, decode_responses=True)`。
- `celery`：`Celery('flask_skeleton')`，加载 `app.tasks.celery_config`。

## `app/responses.py` — 统一响应

- `success(data=None, msg='success', code=0)`：返回 `jsonify({code, msg, data})`。
- `error(code=400, msg='error', data=None)`：返回 `(jsonify({code, msg, data}), code)`，HTTP 状态码与 code 一致。

## `app/decorators.py` — 鉴权装饰器

- `login_required(fn)`：校验 JWT 且 `subject_type == user`，否则 403。
- `admin_required(fn)`：校验 JWT 且 `subject_type == admin_user`，否则 403。

## `app/enums.py` — 枚举

- `SubjectType`：`USER='user'` / `ADMIN='admin_user'`，JWT 主体类型常量。
- `EnableStatus(IntEnum)`：通用启用/禁用状态。

## `app/logging_config.py`
- `setup_logging(app)`：按 `LOG_LEVEL` 配置根 logger 控制台输出，抑制 redis 噪声日志；通过 `_skeleton_handler` 标记避免多次 `create_app` 时累积重复 handler。

## `app/models/`

### `base.py`
- `TimestampMixin`：`created_at` / `updated_at` 时间戳字段。
- `UserTrackMixin`：`user_id` 操作人字段。

### `user.py` — `User`（表 `user`）
- 字段：email / password_hash / nickname / uid / avatar_url / status / last_login_at。
- `set_password(pw)` / `check_password(pw)`：密码哈希设置与校验。
- `to_dict()`：序列化为展示字段（不含敏感信息）。

### `admin_user.py` — `AdminUser`（表 `admin_user`）
- 字段：username / password_hash / role / status / last_login_at。
- `set_password` / `check_password` / `to_dict` 同上。

### `token_blocklist.py` — `TokenBlocklist`（表 `token_blocklist`）
- 字段：jti / subject_type / created_at，登出令牌黑名单持久化。

### `__init__.py`
- 统一 import 各模型并列入 `__all__`，供 `create_app` 触发表注册。

## `app/schemas/auth_schema.py` — 参数校验
- `validate_send_code(data)` → `{email}`：校验邮箱格式。
- `validate_register(data)` → `{email, password, code, nickname}`：校验邮箱/密码强度/验证码/昵称长度。
- `validate_login(data)` → `{email, password}`：校验非空。
- `validate_admin_login(data)` → `{username, password}`：校验非空。
- 校验失败均抛 `ValueError`。

## `app/services/auth_service.py` — `AuthService`
- `send_code(email)`：查重 + 频率锁 + 生成验证码写 Redis + 投递异步邮件。
- `register(email, password, code, nickname)`：校验验证码 → 建用户 → 签发令牌，返回 `{user_id, email, uid, token}`。
- `login(email, password)`：校验密码/状态 → 更新登录时间 → 签发令牌。
- `admin_login(username, password)`：管理员登录，返回 `{admin_id, username, role, token}`。
- `logout(jwt_payload)`：将 jti 加入黑名单（TTL 对齐令牌剩余有效期）。
- `_verify_code` / `_generate_uid` / `_issue_token`：内部辅助（验证码校验 / 唯一 uid / 签发带 claim 令牌）。

## `app/tasks/`

### `__init__.py`
- `init_celery(app)`：用 `app.config` 更新 broker/backend，定义 `ContextTask` 在 `app_context` 中执行任务并在 `finally` 清理 `db.session`。

### `celery_config.py`
- broker(RabbitMQ) / result_backend(Redis) / acks_late 等可靠性配置 / json 序列化 / UTC 时区 / `imports` 任务模块清单。

### `email_tasks.py`
- `send_verification_email(self, to_email, code)`：异步发送验证码邮件，失败重试（max_retries=3，指数退避）。
- `_send(cfg, from_addr, to_email, msg)`：SMTP 发送实现。

## `app/utils/`

### `jwt_helper.py`
- `is_jti_blocklisted(jti)`：Redis 优先 + DB 兜底判断令牌是否注销。
- `add_jti_to_blocklist(jti, subject_type, ttl)`：写 DB + Redis 黑名单。

### `pagination.py`
- `get_page_args()` → `(page, page_size)`：从 query 解析分页参数（pageSize 上限 100）。
- `make_page_result(pagination, items)`：统一分页响应结构。

### `validators.py`
- `is_valid_email(email)` / `is_valid_password(password)`：邮箱格式 / 密码强度校验。

## `app/routes/`

### `__init__.py`
- `register_blueprints(app)`：汇总 api + admin 蓝图并注册。

### `api/__init__.py` / `admin/__init__.py`
- `collect_blueprints()`：返回该端所有蓝图列表，新增路由文件时在此登记。

### `api/auth.py`（`auth_bp`, 前缀 `/api/auth`）
- `send_code` / `register` / `login` / `logout(@login_required)`：C 端认证接口，均带 flasgger docstring。

### `admin/auth.py`（`admin_auth_bp`, 前缀 `/api/admin/auth`）
- `login` / `logout(@admin_required)`：B 端管理员认证接口。
