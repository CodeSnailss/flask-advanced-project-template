from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .base import TimestampMixin


class User(TimestampMixin, db.Model):
    """C 端用户模型（示例）。"""

    __tablename__ = 'user'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    email = db.Column(db.String(255), nullable=False, unique=True, comment='邮箱（登录账号）')
    password_hash = db.Column(db.String(256), nullable=False, comment='密码哈希')
    nickname = db.Column(db.String(80), nullable=False, default='', comment='昵称')
    uid = db.Column(db.String(32), nullable=False, unique=True, comment='用户唯一标识（展示用）')
    avatar_url = db.Column(db.String(512), nullable=False, default='', comment='头像URL')
    status = db.Column(db.SmallInteger, nullable=False, default=1, comment='1正常 0禁用')
    last_login_at = db.Column(db.DateTime, nullable=True, comment='最后登录时间')

    def set_password(self, password):
        """设置密码（哈希存储）。"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """校验明文密码是否匹配。"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """序列化为展示字段（不暴露 status 等内部字段）。"""
        return {
            'id': self.id,
            'email': self.email,
            'uid': self.uid,
            'nickname': self.nickname,
            'avatar_url': self.avatar_url,
        }
