# coding:utf-8

import mistune
from django import template
from django.utils.safestring import mark_safe
from article.sanitize import clean_html

register = template.Library()


@register.filter(is_safe=True)
def markdown_to_html(value):
    return mark_safe(clean_html(mistune.html(value or '')))


@register.filter(is_safe=True)
def sanitize_html(value):
    return mark_safe(clean_html(value or ''))
