[![SVG Banners](https://svg-banners.vercel.app/api?type=origin&text1=flask-advanced-project-template🤠&width=800&height=210)](https://github.com/CodeSnailss/flask-advanced-project-template)

一个通用、标准的 Flask 后端骨架项目，用于日常开发时对照架构、中间件与开发规范。内置应用工厂、分层架构、Celery + RabbitMQ 异步任务、统一响应规范、flasgger 路由注释规范、JWT 鉴权与 Redis 缓存，并提供 Docker 一键部署。

## 特性

- **应用工厂模式**：`create_app()` 集中初始化扩展、JWT 回调、错误处理与蓝图注册
- **分层架构**：路由层 → 服务层 → 数据访问层（Model），职责单一、依赖单向
- **统一响应**：`success()` / `error()` 统一返回 `{code, msg, data}`
- **JWT 鉴权**：单令牌 + `subject_type` claim 区分 C 端 / B 端，配合 Redis + DB 黑名单登出
- **Celery + RabbitMQ**：broker 用 RabbitMQ、result backend 用 Redis，任务绑定 Flask 上下文
- **flasgger 文档**：每个路由带 YAML docstring，访问 `/apidocs` 查看在线 API 文档
- **Docker 自包含**：`docker-compose.yml` 内置 app + worker + nginx + mysql + redis + rabbitmq
- **开箱即用**：`sql/init.sql` 内置示例管理员账号（superadmin / a1b2c3d45），Docker 启动后即可登录 B 端

## 目录结构

```
flask-advanced-project-template/
├── wsgi.py               # Gunicorn 入口
├── celery_worker.py      # Celery worker 入口
├── requirements.txt
├── .env.example          # 环境变量模板
├── Dockerfile
├── docker-compose.yml
├── nginx/default.conf
├── sql/init.sql          # 示例建表 SQL + 初始管理员数据
├── app/
│   ├── __init__.py       # 应用工厂
│   ├── config.py         # 配置类（Dev/Prod）
│   ├── extensions.py     # db / jwt / redis / celery 单例
│   ├── responses.py      # 统一响应
│   ├── decorators.py     # login_required / admin_required
│   ├── enums.py
│   ├── logging_config.py
│   ├── models/           # base / user / admin_user / token_blocklist
│   ├── schemas/          # auth_schema（参数校验）
│   ├── services/         # auth_service（业务逻辑）
│   ├── routes/           # api（C端）/ admin（B端）蓝图
│   ├── tasks/            # celery_config / email_tasks
│   └── utils/            # jwt_helper / pagination / validators
└── docs/                 # 规划文档 / execution 执行说明
```

## 快速启动

### 方式一：Docker（推荐，自包含全套依赖）

```bash
cp .env.example .env.dev_docker   # 按需修改；DB_HOST=mysql REDIS_URL=redis://redis:6379/0 CELERY_BROKER_URL=amqp://guest:guest@rabbitmq:5672//
docker compose up -d --build
```

- 应用（经 nginx）：http://localhost:8080/apidocs
- RabbitMQ 管理台：http://localhost:15672 （guest/guest）

### 方式二：本地开发

```bash
python -m venv .venv && .venv\Scripts\activate   # Windows
pip install -r requirements.txt
cp .env.example .env.dev                          # 修改数据库/Redis/RabbitMQ 连接
# 建表 + 初始管理员：将 sql/init.sql 导入 MySQL

# 启动 Web
python wsgi.py                                    # 或 gunicorn -k gevent wsgi:app
# 启动 Celery worker（新终端）
celery -A celery_worker.celery worker --loglevel=info -P gevent -c 50
```

## 开发规范

- **请求/响应**：所有接口通过 `success()` / `error()` 返回统一结构；参数校验失败抛 `ValueError`，由全局 errorhandler 转 400。
- **路由注释**：每个路由必须编写 flasgger YAML docstring（功能说明、tags、security、parameters、responses），入参/响应变化时同步更新。
- **分层**：路由只做参数校验与响应封装，业务逻辑下沉到 service，数据操作在 model。

更多执行流程与函数职责说明见 `docs/execution/`。
