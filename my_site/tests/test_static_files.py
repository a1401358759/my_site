from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import SimpleTestCase


class StaticFinderTests(SimpleTestCase):
    def test_project_css_is_visible_to_runserver(self):
        self.assertTrue(settings.STATIC_ROOT.endswith("static/"))
        self.assertIsNotNone(finders.find("css/style.css"))
