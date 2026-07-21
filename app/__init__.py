from datetime import timedelta

from flasgger import Swagger
from flask import Flask, jsonify

from .config import get_config
from .extensions import db, jwt
from .logging_config import setup_logging
from .routes import register_blueprints

# Swagger 模板：声明 Bearer 鉴权，便于在 /apidocs 中直接填写 JWT 调试
SWAGGER_TEMPLATE = {
    "securityDefinitions": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "在此填写 'Bearer <token>'",
        }
    }
}


def create_app(config_class=None):
    """应用工厂：初始化扩展、注册 JWT 回调与蓝图。"""
    app = Flask(__name__)
    app.config.from_object(config_class or get_config())

    setup_logging(app)
    _init_extensions(app)
    _register_jwt_callbacks()
    _register_error_handlers(app)

    register_blueprints(app)

    # 导入模型以确保 SQLAlchemy 注册所有表
    with app.app_context():
        from . import models  # noqa: F401

    return app


def _init_extensions(app):
    """初始化 Flask 扩展。"""
    db.init_app(app)
    jwt.init_app(app)
    Swagger(app, template=SWAGGER_TEMPLATE)

    # 将秒配置转换为 timedelta
    expires = app.config.get('JWT_ACCESS_TOKEN_EXPIRES')
    if isinstance(expires, int):
        app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(seconds=expires)

    # 绑定 Celery 到 Flask 应用上下文（任务内可访问 db / config）
    from .tasks import init_celery
    init_celery(app)


def _register_jwt_callbacks():
    """注册 JWT 令牌校验回调，统一 401 响应格式。"""
    from .utils.jwt_helper import is_jti_blocklisted

    @jwt.token_in_blocklist_loader
    def check_if_token_in_blocklist(jwt_header, jwt_payload):
        return is_jti_blocklisted(jwt_payload.get('jti'))

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"code": 401, "msg": "账号登录已失效，请重新登录。", "data": None}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(err):
        return jsonify({"code": 401, "msg": "账号登录已失效，请重新登录。", "data": None}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(err):
        return jsonify({"code": 401, "msg": "缺少或无效的登录凭证。", "data": None}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({"code": 401, "msg": "登录凭证已注销，请重新登录。", "data": None}), 401


def _register_error_handlers(app):
    """注册全局错误处理，统一响应格式。"""

    @app.errorhandler(404)
    def not_found(err):
        return jsonify({"code": 404, "msg": "资源不存在", "data": None}), 404

    @app.errorhandler(ValueError)
    def value_error(err):
        return jsonify({"code": 400, "msg": str(err), "data": None}), 400

    @app.errorhandler(500)
    def server_error(err):
        return jsonify({"code": 500, "msg": "服务器内部错误", "data": None}), 500
