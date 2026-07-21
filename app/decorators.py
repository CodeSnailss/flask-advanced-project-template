from functools import wraps

from flask_jwt_extended import get_jwt, verify_jwt_in_request

from .enums import SubjectType
from .responses import error


def login_required(fn):
    """C 端用户鉴权：要求有效 JWT 且 subject_type == user。"""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get('subject_type') != SubjectType.USER:
            return error(403, '需要用户身份')
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    """B 端管理员鉴权：要求有效 JWT 且 subject_type == admin_user。"""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get('subject_type') != SubjectType.ADMIN:
            return error(403, '需要管理员身份')
        return fn(*args, **kwargs)

    return wrapper
