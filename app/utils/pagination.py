from flask import request

DEFAULT_PAGE = 1
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


def get_page_args():
    """从 query 参数解析分页参数，返回 (page, page_size)。

    - page：页码，默认 1
    - pageSize：每页条数，默认 20，最大 100
    """
    try:
        page = int(request.args.get('page', DEFAULT_PAGE))
    except (TypeError, ValueError):
        page = DEFAULT_PAGE
    try:
        page_size = int(request.args.get('pageSize', DEFAULT_PAGE_SIZE))
    except (TypeError, ValueError):
        page_size = DEFAULT_PAGE_SIZE

    page = max(page, 1)
    page_size = min(max(page_size, 1), MAX_PAGE_SIZE)
    return page, page_size


def make_page_result(pagination, items):
    """统一分页响应格式。

    :param pagination: SQLAlchemy Pagination 对象
    :param items: 已序列化的列表数据
    """
    return {
        "items": items,
        "page": pagination.page,
        "pages": pagination.pages,
        "pageSize": pagination.per_page,
        "total": pagination.total,
    }
