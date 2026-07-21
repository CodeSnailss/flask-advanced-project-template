"""模型统一导出。

新增模型时在此处添加 import 与 __all__，确保 create_app 时被 SQLAlchemy 注册。
"""

from .base import TimestampMixin, UserTrackMixin  # noqa: F401
from .user import User  # noqa: F401
from .admin_user import AdminUser  # noqa: F401
from .token_blocklist import TokenBlocklist  # noqa: F401

__all__ = [
    'TimestampMixin',
    'UserTrackMixin',
    'User',
    'AdminUser',
    'TokenBlocklist',
]
