# -*- coding: utf-8 -*-


class BlogStatus(object):
    DRAFT = 1
    PUBLISHED = 2

    CHOICES = (
        (DRAFT, "草稿"),
        (PUBLISHED, "已发布")
    )


class CarouselImgType(object):
    BANNER = 1
    ADS = 2

    CHOICES = (
        (BANNER, "banner"),
        (ADS, "ads")
    )


class EditorKind(object):
    RichText = 1
    Markdown = 2

    CHOICES = (
        (RichText, "富文本编辑器"),
        (Markdown, "Markdown编辑器")
    )


DOMAIN = 'https://yangsihan.com'


class CommentStatus(object):
    PENDING = 1
    APPROVED = 2
    SPAM = 3

    CHOICES = (
        (PENDING, "待审核"),
        (APPROVED, "已通过"),
        (SPAM, "垃圾评论"),
    )
