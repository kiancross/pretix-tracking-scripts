#
# Copyright (C) 2026 Kian Cross
#

import re

import pytest
from django.template.response import TemplateResponse
from django.urls import clear_url_caches, re_path
from pretix.multidomain import maindomain_urlconf
from pretix.multidomain.plugin_handler import plugin_event_urls

from .utils import TestBase


def plugin_page(request, **kwargs):
    return TemplateResponse(request, "pretixpresale/event/base.html")


@pytest.mark.django_db
class TestPluginPages(TestBase):
    def test_nonce(self, client, organizer, event, monkeypatch):
        path = r"^(?P<organizer>[^/]+)/(?P<event>[^/]+)/plugin-page/$"
        plugin_urls = plugin_event_urls(
            [re_path(path, plugin_page)], plugin="pretix_tracking_scripts"
        )

        monkeypatch.setattr(
            maindomain_urlconf,
            "urlpatterns",
            plugin_urls + maindomain_urlconf.urlpatterns,
        )
        clear_url_caches()

        event.settings.tracking_scripts_google_analytics = "123456789101"

        response = client.get("/%s/%s/plugin-page/" % (organizer.slug, event.slug))

        nonce_match = re.search("nonce-([^ ']+)", response["Content-Security-Policy"])

        assert b"https://www.googletagmanager.com/gtm.js" in response.content
        assert nonce_match
        assert nonce_match.group(1) in response.content.decode()
