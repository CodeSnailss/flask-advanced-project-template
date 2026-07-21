"""JWT 令牌黑名单辅助。

策略：Redis 缓存优先，未命中再回落到 DB 的 token_blocklist 表。
`add_jti_to_blocklist` 在登出时写入黑名单（DB 持久化 + Redis 缓存）。
"""

from ..extensions import redis_client

BLOCKLIST_KEY_PREFIX = 'token_blocklist:'


def is_jti_blocklisted(jti):
    """检查 jti 是否在黑名单中。"""
    if not jti:
        return False

    redis_key = f"{BLOCKLIST_KEY_PREFIX}{jti}"
    try:
        if redis_client.exists(redis_key):
            return True
    except Exception:
        pass  # Redis 不可用时降级到 DB 查询

    try:
        from ..extensions import db
        from ..models import TokenBlocklist
    except ImportError:
        return False

    try:
        exists = (
            db.session.query(TokenBlocklist.id)
            .filter_by(jti=jti)
            .first()
            is not None
        )
        return exists
    except Exception:
        return False


def add_jti_to_blocklist(jti, subject_type='user', ttl=None):
    """将 jti 加入黑名单：写 DB 持久化 + Redis 缓存（带 TTL 与令牌过期对齐）。

    :param jti: JWT 唯一标识
    :param subject_type: 令牌主体类型（user / admin_user）
    :param ttl: Redis 键过期秒数，一般取令牌剩余有效期；None 时不设过期
    """
    if not jti:
        return

    from ..extensions import db
    from ..models import TokenBlocklist

    try:
        if db.session.query(TokenBlocklist.id).filter_by(jti=jti).first() is None:
            db.session.add(TokenBlocklist(jti=jti, subject_type=subject_type))
            db.session.commit()
    except Exception:
        db.session.rollback()

    redis_key = f"{BLOCKLIST_KEY_PREFIX}{jti}"
    try:
        if ttl and ttl > 0:
            redis_client.set(redis_key, '1', ex=int(ttl))
        else:
            redis_client.set(redis_key, '1')
    except Exception:
        pass  # Redis 不可用时依赖 DB 兜底
