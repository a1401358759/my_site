from .comments import add_comments_view, get_comments_view
from .pages import (
    about,
    archive,
    archive_month,
    blog_search,
    classfiDetail,
    detail,
    home,
    links,
    love,
    message,
    my_resume,
    page_not_found,
    tagDetail,
)
from .uploads import upload_file, upload_rich_file

__all__ = [
    "about",
    "add_comments_view",
    "archive",
    "archive_month",
    "blog_search",
    "classfiDetail",
    "detail",
    "get_comments_view",
    "home",
    "links",
    "love",
    "message",
    "my_resume",
    "page_not_found",
    "tagDetail",
    "upload_file",
    "upload_rich_file",
]
