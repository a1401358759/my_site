# -*- coding: utf-8 -*-

from django.core.management.base import BaseCommand
from article.tasks import push_published_urls


class Command(BaseCommand):

    def handle(self, *args, **options):
        self.stdout.write(push_published_urls())
