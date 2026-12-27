from django.test import RequestFactory, SimpleTestCase

from utils.common import form_error
from utils.email import render_mail
from utils.errorcode import ERRORCODE
from utils.paginator import normalize_page_size, paginator_page_list
from utils.response import http_response
from utils.tools import get_clientip


class UtilsTests(SimpleTestCase):
    def test_page_size_is_capped(self):
        self.assertEqual(normalize_page_size(1000), 50)
        self.assertEqual(normalize_page_size("bad"), 10)
        self.assertEqual(normalize_page_size(0), 10)
        self.assertEqual(normalize_page_size(5), 5)

    def test_paginator_page_list_keeps_window(self):
        self.assertEqual(list(paginator_page_list(5, range(1, 5))), [1, 2, 3, 4])
        self.assertEqual(list(paginator_page_list(1, range(1, 11))), [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(list(paginator_page_list(10, range(1, 11))), [4, 5, 6, 7, 8, 9, 10])

    def test_client_ip_ignores_forwarded_header_from_untrusted_proxy(self):
        request = RequestFactory().get(
            "/",
            REMOTE_ADDR="8.8.8.8",
            HTTP_X_FORWARDED_FOR="198.51.100.20",
        )
        self.assertEqual(get_clientip(request), "8.8.8.8")

    def test_client_ip_uses_last_valid_forwarded_address(self):
        request = RequestFactory().get(
            "/",
            REMOTE_ADDR="172.18.0.2",
            HTTP_X_FORWARDED_FOR="invalid, 203.0.113.10, 198.51.100.20",
        )
        self.assertEqual(get_clientip(request), "198.51.100.20")

    def test_render_mail_escapes_values(self):
        html = render_mail("hi {name} {url}", name="<script>", url="https://example.com/?a=1&b=2")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("&amp;", html)

    def test_http_response_defaults_and_context(self):
        response = http_response(None, {"foo": "bar"}, statuscode=ERRORCODE.SUCCESS)
        self.assertEqual(response.status_code, 200)
        payload = response.content.decode()
        self.assertIn('"foo": "bar"', payload)
        self.assertIn('"code": 0', payload)

    def test_form_error_formats_field_errors(self):
        from django import forms

        class DemoForm(forms.Form):
            name = forms.CharField(label="名字")

        form = DemoForm({"name": ""})
        self.assertFalse(form.is_valid())
        self.assertEqual(form_error(form), ["名字:这个字段是必填项。"])
