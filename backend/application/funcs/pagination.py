"""Shared pagination policy for administrator list endpoints."""


def parse_page_window(page_value=None, per_page_value=None):
    try:
        page = int(page_value or 1)
        per_page = int(per_page_value or 25)
    except (TypeError, ValueError) as error:
        raise ValueError("Page and per_page must be whole numbers.") from error
    if page < 1 or page > 1_000_000:
        raise ValueError("Page must be between 1 and 1000000.")
    if per_page < 1 or per_page > 100:
        raise ValueError("per_page must be between 1 and 100.")
    return page, per_page


def paginate_query(query, page, per_page, serializer):
    result = query.paginate(page=page, per_page=per_page, error_out=False)
    return {
        "items": [serializer(item) for item in result.items],
        "total": result.total,
        "page": result.page,
        "per_page": result.per_page,
        "pages": result.pages,
    }
