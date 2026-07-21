from flask import Blueprint, request
from flask_jwt_extended import get_jwt

from ...decorators import login_required
from ...responses import success
from ...schemas.auth_schema import (
    validate_login,
    validate_register,
    validate_send_code,
)
from ...services.auth_service import AuthService

auth_bp = Blueprint('api_auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/send-code', methods=['POST'])
def send_code():
    """发送注册邮箱验证码
    校验邮箱格式与是否已注册后，生成6位验证码存入Redis（TTL 300秒）并异步发送邮件；
    60秒内重复请求同一邮箱将被频率锁拒绝。
    ---
    tags:
      - C端-认证
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
          properties:
            email:
              type: string
              description: 注册邮箱
    responses:
      200:
        description: 验证码已发送（邮件异步投递）
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 0
            msg:
              type: string
              example: 验证码已发送
            data:
              type: boolean
              example: true
      400:
        description: 邮箱格式错误 / 邮箱已注册 / 发送过于频繁
    """
    payload = validate_send_code(request.get_json(silent=True))
    AuthService.send_code(payload['email'])
    return success(True, msg='验证码已发送')


@auth_bp.route('/register', methods=['POST'])
def register():
    """用户注册
    校验邮箱验证码后创建用户（自动生成8位uid、默认昵称取邮箱前缀），成功返回JWT令牌与用户信息。
    ---
    tags:
      - C端-认证
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
            - code
          properties:
            email:
              type: string
              description: 注册邮箱
            password:
              type: string
              description: 密码，8-32位且包含字母和数字
            code:
              type: string
              description: 邮箱验证码（来自send-code接口）
            nickname:
              type: string
              description: 昵称（可选，长度不超过80；不传则默认取邮箱前缀）
    responses:
      200:
        description: 注册成功
        schema:
          type: object
          properties:
            code:
              type: integer
              example: 0
            msg:
              type: string
              example: 注册成功
            data:
              type: object
              properties:
                user_id:
                  type: integer
                  description: 用户ID
                email:
                  type: string
                  description: 邮箱
                uid:
                  type: string
                  description: 用户唯一标识
                token:
                  type: string
                  description: JWT访问令牌
      400:
        description: 参数错误 / 验证码错误或过期 / 邮箱已注册
    """
    payload = validate_register(request.get_json(silent=True))
    data = AuthService.register(
        payload['email'], payload['password'], payload['code'], payload.get('nickname')
    )
    return success(data, msg='注册成功')


@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录
    校验邮箱密码，成功返回JWT令牌与用户信息，并更新最后登录时间。
    ---
    tags:
      - C端-认证
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - email
            - password
          properties:
            email:
              type: string
              description: 登录邮箱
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
                user_id:
                  type: integer
                  description: 用户ID
                email:
                  type: string
                  description: 邮箱
                uid:
                  type: string
                  description: 用户唯一标识
                nickname:
                  type: string
                  description: 昵称
                avatar_url:
                  type: string
                  description: 头像URL
                token:
                  type: string
                  description: JWT访问令牌
      400:
        description: 邮箱或密码错误 / 账号被禁用
    """
    payload = validate_login(request.get_json(silent=True))
    data = AuthService.login(payload['email'], payload['password'])
    return success(data, msg='登录成功')


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """用户登出
    将当前JWT的jti写入黑名单（DB持久化+Redis缓存），后续使用该令牌访问将返回401。
    ---
    tags:
      - C端-认证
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
        description: 需要用户身份（B端令牌不可调用）
    """
    AuthService.logout(get_jwt())
    return success(True, msg='登出成功')
