"""Celery worker 启动入口。

用法：
    celery -A celery_worker.celery worker --loglevel=info
    # gevent 池（IO 密集，如发邮件）：
    #   set CELERY_POOL=gevent  &&  celery -A celery_worker.celery worker -P gevent -c 100
"""
import os

if os.getenv('CELERY_POOL', '').lower() == 'gevent':
    from gevent import monkey
    monkey.patch_all()

from dotenv import load_dotenv

load_dotenv(os.environ.get('ENV_FILE', '.env.dev'))

from app import create_app
from app.extensions import celery  # noqa: E402

# 创建 app 会调用 init_celery(app) 完成上下文绑定
flask_app = create_app()
flask_app.app_context().push()

# 导入任务模块，确保 worker 启动时任务已注册
import app.tasks.email_tasks  # noqa: E402,F401
