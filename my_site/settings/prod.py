import os

from .base import *

DEBUG = os.getenv("DEBUG", "False") == "True"
if not SECRET_KEY and not DEBUG:
    raise RuntimeError("DJANGO_SECRET_KEY is required when DEBUG is False")
_allowed_hosts = os.getenv("ALLOWED_HOSTS", "*")
ALLOWED_HOSTS = [item.strip() for item in _allowed_hosts.split(",") if item.strip()] or ["*"]
