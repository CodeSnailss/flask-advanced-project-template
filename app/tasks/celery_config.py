import os

# Broker: RabbitMQ
broker_url = os.environ.get('CELERY_BROKER_URL', 'amqp://guest:guest@localhost:5672//')

# Result Backend: Redis
result_backend = os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1')

# 可靠性配置
task_acks_late = True
task_reject_on_worker_lost = True
worker_prefetch_multiplier = 1

# 禁用 RabbitMQ 废弃的 global_qos 特性
broker_transport_options = {
    'global_qos': False,
}

# 序列化与时区
task_serializer = 'json'
result_serializer = 'json'
accept_content = ['json']
timezone = 'UTC'
enable_utc = True

# 连接重试（Celery 6.0 要求显式配置）
broker_connection_retry_on_startup = True

# 需要被 worker 加载的任务模块
imports = (
    'app.tasks.email_tasks',
)

# 定时任务示例（beat_schedule），按需启用：
# from celery.schedules import crontab
# beat_schedule = {
#     'demo-every-5-min': {
#         'task': 'app.tasks.email_tasks.send_verification_email',
#         'schedule': crontab(minute='*/5'),
#     },
# }
