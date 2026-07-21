from ..extensions import db


class TokenBlocklist(db.Model):
    """JWT 令牌黑名单（Redis 一级缓存 + DB 持久化兜底）。

    登出时将令牌 jti 写入本表并同步写入 Redis，
    `utils.jwt_helper.is_jti_blocklisted` 据此判定令牌是否已注销。
    """

    __tablename__ = 'token_blocklist'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    jti = db.Column(db.String(36), nullable=False, unique=True, comment='JWT唯一标识')
    subject_type = db.Column(
        db.String(20), nullable=False, default='user', comment='令牌主体类型：user/admin_user'
    )
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.now(), comment='创建时间'
    )
