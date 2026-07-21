import os


class Config:
    """基础配置：所有敏感值从环境变量读取，提供合理默认值。"""

    # ---- 数据库（MySQL）----
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '3306')
    DB_NAME = os.environ.get('DB_NAME', 'flask_skeleton')

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        "?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 3600,
    }

    # ---- JWT ----
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-key')
    JWT_ACCESS_TOKEN_EXPIRES = int(os.environ.get('JWT_ACCESS_TOKEN_EXPIRES', 60 * 60 * 24 * 7))

    # ---- Redis ----
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')

    # ---- Celery（broker=RabbitMQ, backend=Redis）----
    CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', 'amqp://guest:guest@localhost:5672//')
    CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1')

    # ---- SMTP 邮件（注册验证码示例任务）----
    SMTP_HOST = os.environ.get('SMTP_HOST', 'localhost')
    SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
    SMTP_USER = os.environ.get('SMTP_USER', '')
    SMTP_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
    SMTP_USE_TLS = os.environ.get('SMTP_USE_TLS', 'true').lower() == 'true'
    MAIL_FROM = os.environ.get('MAIL_FROM', 'FlaskSkeleton <no-reply@example.com>')

    # ---- 邮箱验证码 ----
    VERIFY_CODE_TTL = int(os.environ.get('VERIFY_CODE_TTL', 300))           # 验证码有效期（秒）
    VERIFY_CODE_LOCK_TTL = int(os.environ.get('VERIFY_CODE_LOCK_TTL', 60))  # 发送频率锁（秒）

    # ---- 日志 ----
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')

    # ---- JSON ----
    JSON_AS_ASCII = False


class DevConfig(Config):
    DEBUG = True
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'DEBUG')


class ProdConfig(Config):
    DEBUG = False


config_map = {
    'dev': DevConfig,
    'prod': ProdConfig,
    'default': DevConfig,
}


def get_config():
    """根据 FLASK_ENV 返回配置类。"""
    env = os.environ.get('FLASK_ENV', 'dev')
    return config_map.get(env, config_map['default'])
