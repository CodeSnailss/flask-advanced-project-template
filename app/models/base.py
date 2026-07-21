from ..extensions import db


class TimestampMixin:
    """公共时间戳字段混入。"""
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.now(), comment='创建时间'
    )
    updated_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.now(),
        onupdate=db.func.now(), comment='更新时间'
    )


class UserTrackMixin:
    """操作人追踪字段混入。"""
    user_id = db.Column(db.BigInteger, nullable=False, default=0, comment='操作人')
