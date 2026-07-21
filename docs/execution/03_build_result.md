# 构建效果

记录本次骨架构建生成的文件、验证方式与示例请求。

## 已生成文件清单

### 根目录
- `wsgi.py` — Gunicorn 入口
- `celery_worker.py` — Celery worker 入口
- `requirements.txt` — 依赖清单（flask / flask-sqlalchemy / flask-jwt-extended / pymysql / cryptography / gunicorn / gevent / redis / requests / flasgger / python-dotenv / celery）
- `.env.example` — 环境变量模板
- `Dockerfile` — Python 3.12-slim + gunicorn/gevent
- `docker-compose.yml` — app + worker + nginx + mysql + redis + rabbitmq（自包含）
- `nginx/default.conf` — 反向代理 /api、/api/admin、swagger
- `sql/init.sql` — user / admin_user / token_blocklist 建表 SQL + 示例管理员（superadmin / a1b2c3d45）
- `.gitignore` — 追加 `.env*` 排除（保留 `.env.example`）
- `README.md` — 项目说明与快速启动

### app 核心
- `app/__init__.py`、`config.py`、`extensions.py`、`responses.py`、`decorators.py`、`enums.py`、`logging_config.py`

### 分层模块
- `app/models/`：`base.py` / `user.py` / `admin_user.py` / `token_blocklist.py` / `__init__.py`
- `app/schemas/`：`auth_schema.py`
- `app/services/`：`auth_service.py`
- `app/routes/`：`__init__.py` + `api/`（`auth.py`）+ `admin/`（`auth.py`）
- `app/tasks/`：`__init__.py` / `celery_config.py` / `email_tasks.py`
- `app/utils/`：`jwt_helper.py` / `pagination.py` / `validators.py`

## 验证方式

### 语法编译（已执行，通过）
```bash
python -m compileall -q app wsgi.py celery_worker.py   # exit 0
```

### 依赖安装后启动验证
```bash
pip install -r requirements.txt
python wsgi.py                 # 访问 http://localhost:5000/apidocs 应看到 6 个认证接口
```

### Docker 验证
```bash
cp .env.example .env.dev_docker
# 修改容器内连接：DB_HOST=mysql, REDIS_URL=redis://redis:6379/0,
#                 CELERY_BROKER_URL=amqp://guest:guest@rabbitmq:5672//,
#                 CELERY_RESULT_BACKEND=redis://redis:6379/1
docker compose up -d --build
# http://localhost:8080/apidocs
```

## 已实现的示例接口

| 方法 | 路径 | 鉴权 | 说明 |
|------|------|------|------|
| POST | `/api/auth/send-code` | 无 | 发送注册验证码 |
| POST | `/api/auth/register` | 无 | 用户注册 |
| POST | `/api/auth/login` | 无 | 用户登录 |
| POST | `/api/auth/logout` | login_required | 用户登出 |
| POST | `/api/admin/auth/login` | 无 | 管理员登录 |
| POST | `/api/admin/auth/logout` | admin_required | 管理员登出 |

## 示例请求

```bash
# 1. 发送验证码
curl -X POST http://localhost:5000/api/auth/send-code \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com"}'

# 2. 注册（code 来自邮件/Redis）
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"abc12345","code":"123456"}'

# 3. 登录
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"abc12345"}'

# 4. 登出（带 token）
curl -X POST http://localhost:5000/api/auth/logout \
  -H "Authorization: Bearer <token>"

# 5. 管理员登录（内置账号）
curl -X POST http://localhost:5000/api/admin/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"superadmin","password":"a1b2c3d45"}'

# 6. 管理员登出（带 token）
curl -X POST http://localhost:5000/api/admin/auth/logout \
  -H "Authorization: Bearer <token>"
```

统一响应示例：
```json
{ "code": 0, "msg": "登录成功", "data": { "user_id": 1, "token": "..." } }
```
错误响应示例：
```json
{ "code": 400, "msg": "邮箱格式不正确", "data": null }
```

## 后续扩展指引

- **新增业务模块**：按 `model → schema → service → route` 顺序添加，并在对应 `collect_blueprints()` 与 `models/__init__.py` 登记。
- **新增异步任务**：在 `app/tasks/` 新建任务文件，加入 `celery_config.py` 的 `imports` 与 `celery_worker.py` 的导入。
- **数据库迁移**：如需版本化管理，可引入 Flask-Migrate 替代手写 `sql/init.sql`。
