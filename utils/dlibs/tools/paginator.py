from django.core.paginator import Paginator, EmptyPage, InvalidPage


def paginator_page_list(number, page_range):
    PAGE_SHOW = 7
    number = int(number)
    if len(page_range) <= PAGE_SHOW:
        return page_range
    if number <= 4:
        return page_range[0:PAGE_SHOW]
    if (len(page_range) - number) < 4:
        return page_range[(len(page_range) - PAGE_SHOW) : len(page_range)]
    return page_range[(number - 4) : (number + 3)]


MAX_PAGE_SIZE = 50


def normalize_page_size(page_size, default=10):
    try:
        page_size = int(page_size)
    except (TypeError, ValueError):
        return default
    if page_size < 1:
        return default
    return min(page_size, MAX_PAGE_SIZE)


def paginate(info_list, page_num=1, page_size=10, page_list=True):
    """如果page_num超过最大页数，返回最后一页"""
    total = 0
    page_size = normalize_page_size(page_size)
    try:
        paginator = Paginator(info_list, page_size)
        total = paginator.count
        objects = paginator.page(page_num)
        if page_list:
            objects.page_list = paginator_page_list(
                page_num, [i for i in paginator.page_range]
            )
    except (EmptyPage, InvalidPage):
        objects = paginator.page(paginator.num_pages)
        if page_list:
            objects.page_list = paginator_page_list(
                paginator.num_pages, paginator.page_range
            )

    return objects, total
