"""蓝图注册入口。

register_blueprints(app) 汇总 C 端（api）与 B 端（admin）蓝图并注册到 app。
"""


def register_blueprints(app):
    """注册所有蓝图到 Flask app。"""
    from .api import collect_blueprints as collect_api
    from .admin import collect_blueprints as collect_admin

    for bp in collect_api():
        app.register_blueprint(bp)
    for bp in collect_admin():
        app.register_blueprint(bp)
