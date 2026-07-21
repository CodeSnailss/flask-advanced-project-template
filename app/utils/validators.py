import re

EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')


def is_valid_email(email):
    """校验邮箱格式是否合法。"""
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_RE.match(email.strip()))


def is_valid_password(password):
    """校验密码强度：长度 8-32，至少包含字母和数字。"""
    if not password or not isinstance(password, str):
        return False
    if not (8 <= len(password) <= 32):
        return False
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)
    return has_letter and has_digit
