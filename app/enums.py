from enum import IntEnum


class SubjectType:
    """JWT subject 类型，用于区分 C 端用户与 B 端管理员令牌。"""
    USER = 'user'
    ADMIN = 'admin_user'


class EnableStatus(IntEnum):
    """通用启用/禁用状态。"""
    DISABLED = 0
    ENABLED = 1
