from flask import Blueprint, request
from flask_jwt_extended import get_jwt

from ...decorators import admin_required
from ...responses import success
from ...schemas.auth_schema import validate_admin_login
from ...services.auth_service import AuthService

admin_auth_bp = Blueprint('admin_auth', __name__, url_prefix='/api/admin/auth')


@admin_auth_bp.route('/login', methods=['POST'])
def login():
    """管理员登录
    校验用户名密码，成功返回JWT令牌（subject_type=admin_user）与管理员信息。
    ---
    tags:
      - B端-认证
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - username
            - password
          properties:
            username:
              type: string
              description: 管理员用户名
            password:
              type: string
              description: 密码
    responses:
      200:
        description: 登录成功
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 0
            msg:
              type: string
              example: 登录成功
            data:
              type: object
              properties:
                admin_id:
                  type: integer
                  description: 管理员ID
                username:
                  type: string
                  description: 用户名
                role:
                  type: string
                  description: 角色（super_admin/admin/operator）
                token:
                  type: string
                  description: JWT访问令牌
      400:
        description: 用户名或密码错误 / 账号被禁用
    """
    payload = validate_admin_login(request.get_json(silent=True))
    data = AuthService.admin_login(payload['username'], payload['password'])
    return success(data, msg='登录成功')


@admin_auth_bp.route('/logout', methods=['POST'])
@admin_required
def logout():
    """管理员登出
    将当前JWT的jti写入黑名单（DB持久化+Redis缓存），后续使用该令牌访问将返回401。
    ---
    tags:
      - B端-认证
    security:
      - Bearer: []
    responses:
      200:
        description: 登出成功
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 0
            msg:
              type: string
              example: 登出成功
            data:
              type: boolean
              example: true
      401:
        description: 缺少或无效的登录凭证
      403:
        description: 需要管理员身份（C端令牌不可调用）
    """
    AuthService.logout(get_jwt())
    return success(True, msg='登出成功')
