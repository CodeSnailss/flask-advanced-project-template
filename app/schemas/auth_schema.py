"""认证参数校验。

轻量级校验函数，各函数校验通过返回规整后的 dict，
校验失败抛出 ValueError（由全局 errorhandler 统一转 400 响应）。
"""

from ..utils.validators import is_valid_email, is_valid_password


def validate_send_code(data):
    """校验发送验证码入参：email。"""
    data = data or {}
    email = (data.get('email') or '').strip().lower()
    if not is_valid_email(email):
        raise ValueError('邮箱格式不正确')
    return {'email': email}


def validate_register(data):
    """校验注册入参：email / password / code / nickname(可选)。"""
    data = data or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    code = (data.get('code') or '').strip()
    nickname = data.get('nickname')
    if not is_valid_email(email):
        raise ValueError('邮箱格式不正确')
    if not is_valid_password(password):
        raise ValueError('密码需为8-32位且包含字母和数字')
    if not code:
        raise ValueError('验证码不能为空')
    if nickname is not None:
        nickname = nickname.strip()
        if len(nickname) > 80:
            raise ValueError('昵称长度不能超过80个字符')
    return {'email': email, 'password': password, 'code': code, 'nickname': nickname}


def validate_login(data):
    """校验登录入参：email / password。"""
    data = data or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    if not email:
        raise ValueError('邮箱不能为空')
    if not password:
        raise ValueError('密码不能为空')
    return {'email': email, 'password': password}


def validate_admin_login(data):
    """校验管理员登录入参：username / password。"""
    data = data or {}
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    if not username:
        raise ValueError('用户名不能为空')
    if not password:
        raise ValueError('密码不能为空')
    return {'username': username, 'password': password}
