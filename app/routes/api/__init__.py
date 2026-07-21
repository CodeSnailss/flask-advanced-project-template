"""C 端（前台）蓝图包。

新增功能路由文件后，在 collect_blueprints() 中登记对应蓝图。
"""


def collect_blueprints():
    """收集所有 C 端蓝图，返回蓝图列表。"""
    from .auth import auth_bp

    return [auth_bp]
