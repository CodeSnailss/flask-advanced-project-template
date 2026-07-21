from flask import jsonify


def success(data=None, msg='success', code=0):
    """成功响应，统一返回 {code, msg, data}。"""
    return jsonify({'code': code, 'msg': msg, 'data': data})


def error(code=400, msg='error', data=None):
    """错误响应，HTTP 状态码与 code 保持一致。"""
    return jsonify({'code': code, 'msg': msg, 'data': data}), code
