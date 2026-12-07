#
# Copyright (C) 2026 Kian Cross
#

import re

import pytest
from django.template.response import TemplateResponse
from django.urls import clear_url_caches, include, re_path
from pretix.multidomain import maindomain_urlconf
from pretix.multidomain.plugin_handler import plugin_event_urls

from .utils import TestBase


def plugin_page(request, **kwargs):
    return TemplateResponse(request, "pretixpresale/event/base.html")


@pytest.mark.django_db
class TestPluginPages(TestBase):
    @pytest.fixture(autouse=True)
    def plugin_page_url(self, monkeypatch):
        """
        Serves `plugin_page` at /<organizer>/<event>/plugin-page/ in the same
        way as pretix serves the event pages of a plugin.
        """

        patterns = plugin_event_urls(
            [re_path(r"^plugin-page/$", plugin_page)],
            plugin="pretix_tracking_scripts",
        )

        with monkeypatch.context() as patch:
            patch.setattr(
                maindomain_urlconf,
                "urlpatterns",
                [
                    re_path(
                        r"^(?P<organizer>[^/]+)/(?P<event>[^/]+)/",
                        include((patterns, "test_plugin")),
                    ),
                    *maindomain_urlconf.urlpatterns,
                ],
            )
            clear_url_caches()
            yield

        clear_url_caches()

    def test_nonce(self, client, organizer, event):
        """Check that the scripts can run on a page that a plugin serves."""

        event.settings.tracking_scripts_google_analytics = "123456789101"

        response = client.get("/%s/%s/plugin-page/" % (organizer.slug, event.slug))

        nonce_match = re.search("nonce-([^ ']+)", response["Content-Security-Policy"])

        assert b"https://www.googletagmanager.com/gtag/js" in response.content
        assert nonce_match
        assert nonce_match.group(1) in response.content.decode()
