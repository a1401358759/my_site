import os

from django.conf import settings
from django.contrib.staticfiles.finders import BaseFinder
from django.utils._os import safe_join


class StaticRootFinder(BaseFinder):
    """Let runserver find files that already live in STATIC_ROOT."""

    def check(self, **kwargs):
        return []

    def find(self, path, find_all=False):
        if not settings.STATIC_ROOT:
            return [] if find_all else None
        fullpath = safe_join(settings.STATIC_ROOT, path)
        if os.path.isfile(fullpath):
            return [fullpath] if find_all else fullpath
        return [] if find_all else None

    def list(self, ignore_patterns):
        return []
