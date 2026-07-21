"""日志配置模块。

封装 setup_logging(app)，根据 app.config 配置全局日志。
目前仅控制台输出，后续如需文件日志可在此模块扩展 RotatingFileHandler。
"""

import logging


def setup_logging(app):
    """根据 app.config 配置全局日志。

    - 控制台 handler 始终启用
    - 抑制 redis 等噪声 logger
    - 日志级别由 LOG_LEVEL 配置项控制（默认 INFO）
    """
    level = app.config.get('LOG_LEVEL', 'INFO')
    fmt = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免多次 create_app 时累积重复 handler
    if not any(
        isinstance(h, logging.StreamHandler) and getattr(h, '_skeleton_handler', False)
        for h in root_logger.handlers
    ):
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(fmt))
        console_handler._skeleton_handler = True
        root_logger.addHandler(console_handler)

    logging.getLogger('redis').setLevel(logging.INFO)
