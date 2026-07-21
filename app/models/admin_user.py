from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from .base import TimestampMixin


class AdminUser(TimestampMixin, db.Model):
    """后台管理员模型（示例）。"""

    __tablename__ = 'admin_user'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), nullable=False, unique=True, comment='用户名')
    password_hash = db.Column(db.String(256), nullable=False, comment='密码哈希')
    role = db.Column(db.String(20), nullable=False, default='admin', comment='角色：super_admin/admin/operator')
    status = db.Column(db.SmallInteger, nullable=False, default=1, comment='1正常 0禁用')
    last_login_at = db.Column(db.DateTime, nullable=True, comment='最后登录时间')

    def set_password(self, password):
        """设置密码（哈希存储）。"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """校验明文密码是否匹配。"""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """序列化为展示字段（不含敏感信息）。"""
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'status': self.status,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
