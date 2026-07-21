"""Celery 应用初始化。

celery 实例在 app/extensions.py 中创建并加载 celery_config，
这里提供 init_celery(app)：绑定 Flask 应用上下文（ContextTask），
使任务内部可以访问 db / current_app.config 等。
"""

from ..extensions import celery


def init_celery(app):
    """将 Celery 与 Flask app 绑定，任务在 app 上下文中执行。"""
    celery.conf.update(
        broker_url=app.config['CELERY_BROKER_URL'],
        result_backend=app.config['CELERY_RESULT_BACKEND'],
    )

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                try:
                    return self.run(*args, **kwargs)
                finally:
                    from ..extensions import db
                    db.session.remove()

    celery.Task = ContextTask
    return celery
