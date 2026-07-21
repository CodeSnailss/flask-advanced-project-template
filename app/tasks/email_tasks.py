import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr, parseaddr

from flask import current_app

from ..extensions import celery


@celery.task(name='app.tasks.email_tasks.send_verification_email', bind=True, max_retries=3)
def send_verification_email(self, to_email, code):
    """异步发送注册验证码邮件。

    :param to_email: 收件邮箱
    :param code: 6位验证码
    失败时最多重试 3 次（指数退避）。
    """
    cfg = current_app.config
    subject = '注册验证码'
    body = (
        f'您的验证码是：{code}\n\n'
        f'验证码 {cfg["VERIFY_CODE_TTL"] // 60} 分钟内有效，请勿泄露给他人。\n'
        '如非本人操作，请忽略此邮件。'
    )

    msg = MIMEText(body, 'plain', 'utf-8')
    msg['Subject'] = subject
    from_name, from_addr = parseaddr(cfg['MAIL_FROM'])
    msg['From'] = formataddr((from_name or 'FlaskSkeleton', from_addr))
    msg['To'] = to_email

    try:
        _send(cfg, from_addr, to_email, msg)
    except Exception as exc:
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)

    return {'to': to_email, 'sent': True}


def _send(cfg, from_addr, to_email, msg):
    """通过 SMTP 发送邮件，按配置决定是否使用 TLS。"""
    with smtplib.SMTP(cfg['SMTP_HOST'], cfg['SMTP_PORT'], timeout=15) as server:
        if cfg['SMTP_USE_TLS']:
            server.starttls()
        if cfg['SMTP_USER']:
            server.login(cfg['SMTP_USER'], cfg['SMTP_PASSWORD'])
        server.sendmail(from_addr, [to_email], msg.as_string())
