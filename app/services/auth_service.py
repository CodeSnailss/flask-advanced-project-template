"""认证业务服务：验证码 / 注册 / 登录 / 登出（C 端与 B 端）。

设计要点：
- 验证码存 Redis（verify_code:{email} TTL 300），并加频率锁（verify_code_lock:{email} TTL 60）
- JWT payload 携带 subject_type 区分 C 端(user)/B 端(admin_user)
- 登出将 jti 写入黑名单（DB + Redis），Redis TTL 与令牌剩余有效期对齐
"""

import random
import string
from datetime import datetime

from flask import current_app
from flask_jwt_extended import create_access_token

from ..enums import SubjectType
from ..extensions import db, redis_client
from ..models import AdminUser, User
from ..tasks.email_tasks import send_verification_email
from ..utils.jwt_helper import add_jti_to_blocklist

CODE_KEY_PREFIX = 'verify_code:'
CODE_LOCK_PREFIX = 'verify_code_lock:'


class AuthService:
    """认证相关业务逻辑封装（无状态，方法均为 staticmethod）。"""

    @staticmethod
    def send_code(email):
        """生成验证码并异步发送。

        - 邮箱已注册则拒绝
        - 60 秒内重复发送则拒绝（频率锁）
        """
        if User.query.filter_by(email=email).first():
            raise ValueError('该邮箱已注册')

        lock_key = f"{CODE_LOCK_PREFIX}{email}"
        if redis_client.get(lock_key):
            raise ValueError('验证码发送过于频繁，请稍后再试')

        code = ''.join(random.choices(string.digits, k=6))
        cfg = current_app.config
        redis_client.set(f"{CODE_KEY_PREFIX}{email}", code, ex=cfg['VERIFY_CODE_TTL'])
        redis_client.set(lock_key, '1', ex=cfg['VERIFY_CODE_LOCK_TTL'])

        send_verification_email.delay(email, code)
        return True

    @staticmethod
    def register(email, password, code, nickname=None):
        """校验验证码后创建用户并签发令牌。

        nickname 可选，未传时默认取邮箱前缀。
        返回扁平结构 {user_id, email, uid, token}。
        """
        AuthService._verify_code(email, code)

        if User.query.filter_by(email=email).first():
            raise ValueError('该邮箱已注册')

        nickname = (nickname or '').strip() or email.split('@')[0]
        user = User(email=email, nickname=nickname, uid=AuthService._generate_uid())
        user.set_password(password)
        user.last_login_at = datetime.utcnow()
        db.session.add(user)
        db.session.commit()

        redis_client.delete(f"{CODE_KEY_PREFIX}{email}")
        token = AuthService._issue_token(user.id, SubjectType.USER)
        return {'user_id': user.id, 'email': user.email, 'uid': user.uid, 'token': token}

    @staticmethod
    def login(email, password):
        """C 端邮箱密码登录，校验通过签发令牌。

        返回扁平结构 {user_id, email, uid, nickname, avatar_url, token}。
        """
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            raise ValueError('邮箱或密码错误')
        if user.status != 1:
            raise ValueError('账号已被禁用')

        user.last_login_at = datetime.utcnow()
        db.session.commit()
        token = AuthService._issue_token(user.id, SubjectType.USER)
        return {
            'user_id': user.id,
            'email': user.email,
            'uid': user.uid,
            'nickname': user.nickname,
            'avatar_url': user.avatar_url,
            'token': token,
        }

    @staticmethod
    def admin_login(username, password):
        """B 端管理员登录，校验通过签发令牌。

        返回扁平结构 {admin_id, username, role, token}。
        """
        admin = AdminUser.query.filter_by(username=username).first()
        if not admin or not admin.check_password(password):
            raise ValueError('用户名或密码错误')
        if admin.status != 1:
            raise ValueError('账号已被禁用')

        admin.last_login_at = datetime.utcnow()
        db.session.commit()
        token = AuthService._issue_token(admin.id, SubjectType.ADMIN)
        return {'admin_id': admin.id, 'username': admin.username, 'role': admin.role, 'token': token}

    @staticmethod
    def logout(jwt_payload):
        """将当前令牌加入黑名单。"""
        jti = jwt_payload.get('jti')
        subject_type = jwt_payload.get('subject_type', SubjectType.USER)
        ttl = None
        exp = jwt_payload.get('exp')
        if exp:
            ttl = int(exp - datetime.utcnow().timestamp())
        add_jti_to_blocklist(jti, subject_type, ttl)
        return True

    # ---- 内部辅助 ----

    @staticmethod
    def _verify_code(email, code):
        """从 Redis 读取验证码并校验。"""
        cached = redis_client.get(f"{CODE_KEY_PREFIX}{email}")
        if not cached:
            raise ValueError('验证码已过期，请重新获取')
        if cached != code:
            raise ValueError('验证码错误')

    @staticmethod
    def _generate_uid():
        """生成唯一 8 位字母数字 uid。"""
        alphabet = string.ascii_uppercase + string.digits
        for _ in range(10):
            uid = ''.join(random.choices(alphabet, k=8))
            if not User.query.filter_by(uid=uid).first():
                return uid
        raise ValueError('uid 生成失败，请重试')

    @staticmethod
    def _issue_token(subject_id, subject_type):
        """签发携带 subject_type 的访问令牌。"""
        return create_access_token(
            identity=str(subject_id),
            additional_claims={'subject_type': subject_type},
        )
