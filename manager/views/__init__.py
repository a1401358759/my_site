from .auth import change_passwd_view, login_view, logout_view
from .blog import (
    blog_create_view,
    blog_del_view,
    blog_edit_view,
    blog_list_view,
    blog_update_status_view,
)
from .carousel import add_carousel_view, carousel_list_view, del_carousel_view
from .comments import (
    clear_caches_view,
    comment_del_view,
    comment_list_view,
    comment_update_status_view,
)
from .helpers import _safe_back_url
from .links import add_friend_link_view, del_friend_link_view, friend_link_list_view
from .music import add_music_view, del_music_view, music_list_view
from .ownmessage import (
    add_ownmessage_view,
    del_ownmessage_view,
    edit_ownmessage_view,
    ownmessage_list_view,
)
from .taxonomy import (
    add_author_view,
    add_classification_view,
    add_tag_view,
    author_list_view,
    classification_list_view,
    del_author_view,
    del_classification_view,
    del_tag_view,
    tag_list_view,
)

__all__ = [
    "add_author_view",
    "add_carousel_view",
    "add_classification_view",
    "add_friend_link_view",
    "add_music_view",
    "add_ownmessage_view",
    "add_tag_view",
    "author_list_view",
    "blog_create_view",
    "blog_del_view",
    "blog_edit_view",
    "blog_list_view",
    "blog_update_status_view",
    "carousel_list_view",
    "change_passwd_view",
    "classification_list_view",
    "clear_caches_view",
    "comment_del_view",
    "comment_list_view",
    "comment_update_status_view",
    "del_author_view",
    "del_carousel_view",
    "del_classification_view",
    "del_friend_link_view",
    "del_music_view",
    "del_ownmessage_view",
    "del_tag_view",
    "edit_ownmessage_view",
    "friend_link_list_view",
    "login_view",
    "logout_view",
    "music_list_view",
    "ownmessage_list_view",
    "tag_list_view",
    "_safe_back_url",
]
