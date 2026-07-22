# Flask 通用骨架项目实施计划

## 1. 需求概述

将 `flask-advanced-project-template` 仓库打造为一个通用且标准的 Flask 骨架项目，包含：

- 应用工厂模式（create_app）
- 分层架构：路由层 → 服务层 → 数据访问层（Model）
- Celery + RabbitMQ 异步任务体系
- 统一请求/响应规范
- flasgger 路由注释规范
- JWT 鉴权（单令牌 + `subject_type` 声明区分 C端/B端，非双令牌）
- Redis 缓存
- Docker 部署支持
- 日志配置

骨架项目不包含具体业务代码，仅保留通用基础设施 + 一个示例模块（auth）演示各层如何协作。

## 2. 文件结构变更

### 新建文件

```
flask-advanced-project-template/
├── wsgi.py                          # Gunicorn 入口（load_dotenv(ENV_FILE) 后 create_app）
├── celery_worker.py                 # Celery worker 入口（create_app + app_context().push() + 导入任务模块）
├── requirements.txt                 # 依赖清单
├── .env.example                     # 环境变量模板
├── Dockerfile                       # 生产镜像
├── docker-compose.yml               # 开发编排（app + worker + nginx + mysql + redis + rabbitmq）
├── nginx/
│   └── default.conf                 # Nginx 反向代理配置
├── sql/
│   └── init.sql                     # 示例建表 SQL
├── app/
│   ├── __init__.py                  # 应用工厂 create_app()
│   ├── config.py                    # 配置类（Dev/Prod）
│   ├── extensions.py                # 扩展单例（db / jwt / redis / celery）
│   ├── responses.py                 # 统一响应 success() / error()
│   ├── decorators.py                # 鉴权装饰器 login_required / admin_required
│   ├── enums.py                     # 通用枚举（SubjectType 等）
│   ├── logging_config.py            # 日志配置
│   ├── models/
│   │   ├── __init__.py              # 模型统一导出
│   │   ├── base.py                  # TimestampMixin / UserTrackMixin
│   │   ├── user.py                  # 示例：C端用户模型
│   │   ├── admin_user.py            # 示例：B端管理员模型
│   │   └── token_blocklist.py       # JWT 黑名单模型
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── auth_schema.py           # 示例：认证参数校验
│   ├── services/
│   │   ├── __init__.py
│   │   └── auth_service.py          # 示例：认证业务逻辑
│   ├── routes/
│   │   ├── __init__.py              # 蓝图注册入口
│   │   ├── api/                     # C端路由
│   │   │   ├── __init__.py          # collect_blueprints()
│   │   │   └── auth.py              # 示例：注册/登录/登出
│   │   └── admin/                   # B端路由
│   │       ├── __init__.py          # collect_blueprints()
│   │       └── auth.py              # 示例：管理员登录
│   ├── tasks/
│   │   ├── __init__.py              # init_celery(app) 上下文绑定
│   │   ├── celery_config.py         # Celery 配置（broker=RabbitMQ, backend=Redis）
│   │   └── email_tasks.py           # 示例：异步邮件任务
│   └── utils/
│       ├── __init__.py
│       ├── jwt_helper.py            # JWT 黑名单辅助
│       ├── pagination.py            # 分页参数解析与响应
│       └── validators.py            # 通用校验（邮箱/密码）
├── docs/
│   └── plan/
│       └── implementation_plan_flask_skeleton.md  （本文件）
└── README.md                        # 更新：项目说明与使用指南
```

### 修改文件

- `README.md` — 补充项目说明、架构图、快速启动指南
- `.gitignore` — 补充 `.env*` 排除规则（保留 `.env.example`）

## 3. 核心组件/函数设计

### 3.1 应用工厂 `app/__init__.py`

- `create_app(config_class=None)` — 创建 Flask app，依次调用：
  - `setup_logging(app)` — 日志
  - `_init_extensions(app)` — db / jwt / Swagger / Celery
  - `_register_jwt_callbacks()` — 统一 401 响应格式
  - `_register_error_handlers(app)` — 404 / 500 / ValueError 统一处理
  - `register_blueprints(app)` — 注册 C端/B端蓝图
  - 导入 models 确保表注册

### 3.2 配置 `app/config.py`

- `Config` 基类：DB / JWT / Redis / Celery / SMTP / 日志
- `DevConfig` / `ProdConfig` 子类
- `get_config()` 根据 `FLASK_ENV` 返回对应配置类
- 所有敏感值从环境变量读取，提供合理默认值

### 3.3 扩展单例 `app/extensions.py`

- `db = SQLAlchemy(session_options={"expire_on_commit": False})`
- `jwt = JWTManager()`
- `redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)`
- `celery = Celery('flask_skeleton')` + `celery.config_from_object('app.tasks.celery_config')`

### 3.4 统一响应 `app/responses.py`

- `success(data=None, msg='success', code=0)` → `jsonify({code, msg, data})`
- `error(code=400, msg='error', data=None)` → `jsonify({code, msg, data}), code`

### 3.5 鉴权装饰器 `app/decorators.py`

- 采用**单令牌 + 身份声明**机制：登录时 `create_access_token(identity, additional_claims={'subject_type': SubjectType.XXX})`，装饰器读取 claim 校验身份，而非签发两个独立 token。
- `login_required` — C端用户鉴权（`claims['subject_type'] == SubjectType.USER`，否则 403）
- `admin_required` — B端管理员鉴权（`claims['subject_type'] == SubjectType.ADMIN`，否则 403）
- `subject_type` 取值统一由 `app/enums.py` 的 `SubjectType` 枚举定义（`USER` / `ADMIN`），路由与装饰器一律引用枚举，禁止散落字符串字面量。

### 3.6 Celery 任务体系 `app/tasks/`

- `__init__.py` — `init_celery(app)` 绑定 Flask 上下文（`ContextTask`）：从 `app.config` 读取 `broker_url` / `result_backend`；任务在 `app.app_context()` 中执行，`finally` 中 `db.session.remove()` 释放连接，避免 worker 连接泄漏。
- `celery_config.py` — broker(RabbitMQ) / backend(Redis) / 可靠性配置 / 序列化 / 时区
- `email_tasks.py` — 示例异步邮件任务（`send_verification_email`，max_retries=3）
- `celery_worker.py`（项目根）— worker 启动入口：可选 `gevent monkey.patch_all()` → `load_dotenv(ENV_FILE)` → `create_app()`（内部调用 `init_celery`）→ `app_context().push()` → 导入 `app.tasks.email_tasks` 确保任务注册。启动命令：`celery -A celery_worker.celery worker -P gevent -c <N> --loglevel=info`。

### 3.7 路由层 `app/routes/`

- `__init__.py` — `register_blueprints(app)` 汇总注册
- `api/` — C端蓝图，url_prefix `/api`
- `admin/` — B端蓝图，url_prefix `/api/admin`
- 每个路由文件使用 flasgger docstring 规范

### 3.8 服务层 `app/services/`

- `auth_service.py` — 示例：验证码发送/校验、注册、登录、登出
- 无状态类方法，依赖通过 import 注入（db / redis_client / models）

### 3.9 数据模型 `app/models/`

- `base.py` — `TimestampMixin`（created_at / updated_at）、`UserTrackMixin`
- `user.py` — 示例 C端用户（email / password_hash / nickname / uid / status）
- `admin_user.py` — 示例 B端管理员（username / password_hash / role / status）
- `token_blocklist.py` — JWT 黑名单

### 3.10 Schema 校验层 `app/schemas/`

- `auth_schema.py` — 轻量级校验函数，校验失败抛 ValueError（由全局 errorhandler 转 400）

### 3.11 工具层 `app/utils/`

- `jwt_helper.py` — 黑名单检查（Redis 优先 + DB 兜底）
- `pagination.py` — `get_page_args()` / `make_page_result()`
- `validators.py` — `is_valid_email()` / `is_valid_password()`

### 3.12 Docker 部署

- `Dockerfile` — Python 3.12-slim 基础镜像；app 使用 gunicorn + gevent 启动（`gunicorn -k gevent -w 1 -b 0.0.0.0:5000 ... wsgi:app`）
- `docker-compose.yml` — app + worker + nginx + mysql + redis + rabbitmq（**自包含、开箱即用**，中间件全部内置到同一 compose，方便直接 `docker compose up` 起全套依赖）
- `nginx/default.conf` — 反向代理到 app:5000

## 4. 数据流与逻辑

### 请求处理流

```
HTTP Request
  → Nginx (反向代理)
  → Flask Route (蓝图匹配)
  → Schema 校验 (validate_xxx → ValueError → 400)
  → Service 层 (业务逻辑)
  → Model 层 (SQLAlchemy ORM)
  → responses.success() / error()
  → HTTP Response {code, msg, data}
```

### 异步任务流

```
Service 层调用 task.delay()
  → Celery → RabbitMQ (broker)
  → Celery Worker (ContextTask, app_context)
  → 执行任务逻辑（可访问 db / config）
  → 结果存入 Redis (result backend)
```

### JWT 鉴权流

```
登录 → create_access_token(identity, additional_claims={subject_type})  # 单令牌
请求 → @login_required / @admin_required
  → verify_jwt_in_request()
  → check claims.subject_type == SubjectType.USER / ADMIN
  → token_in_blocklist_loader (Redis → DB)
  → 通过 / 401(无效/过期/注销) / 403(身份不匹配)
```

## 5. 已确认决策

1. **数据库**：保留 MySQL（pymysql），docker-compose 中包含 MySQL 服务。
2. **示例模块**：auth 模块（邮箱注册/登录/登出 + 管理员登录）作为 CRUD 全链路示例。
3. **Docker**：使用标准 `python:3.12-slim` 镜像，标准配置。
4. **环境变量**：`.env.example` 包含所有需配置项的占位符，不含真实密钥；入口文件（`wsgi.py` / `celery_worker.py`）通过 `load_dotenv(os.environ.get('ENV_FILE', '.env.dev'))` 加载，切换环境仅需改 `ENV_FILE`。
5. **依赖清单**：`requirements.txt` 至少包含 `flask` / `flask-sqlalchemy` / `flask-jwt-extended` / `pymysql` / `redis` / `celery` / `flasgger` / `python-dotenv` / `gunicorn` / `gevent`（gunicorn+gevent 用于生产及 IO 密集型异步任务）。
6. **JWT 机制**：单令牌 + `subject_type` claim 区分 C端/B端，非双令牌方案。
