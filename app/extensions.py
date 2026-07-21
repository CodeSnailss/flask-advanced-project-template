import os

import redis
from celery import Celery
from flask_jwt_extended import JWTManager
from flask_sqlalchemy import SQLAlchemy

# SQLAlchemy 单例（expire_on_commit=False，避免提交后属性过期触发再次查询）
db = SQLAlchemy(session_options={"expire_on_commit": False})

# JWT 管理器
jwt = JWTManager()

# Redis 客户端：用于 JWT 令牌黑名单缓存、邮箱验证码
_redis_url = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
redis_client = redis.Redis.from_url(_redis_url, decode_responses=True)

# Celery 单例：broker=RabbitMQ，backend=Redis
celery = Celery('flask_skeleton')
celery.config_from_object('app.tasks.celery_config')
