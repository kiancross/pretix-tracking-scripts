#
# Copyright (C) 2026 Kian Cross
#

import pytest

from .utils import TestBase


@pytest.mark.django_db
class TestCookieConsent(TestBase):
    def test_providers(self, client, organizer, event):
        """
        Check that the cookie dialog asks for consent to each configured
        script, under the name that the script reads the consent from.
        """

        organizer.settings.cookie_consent = True
        event.settings.tracking_scripts_google_analytics = "123456789101"

        response = client.get("/%s/%s/" % (organizer.slug, event.slug), follow=True)

        assert b'name="tracking_scripts_google_analytics"' in response.content
        assert b"{}).tracking_scripts_google_analytics;" in response.content
        assert b'name="tracking_scripts_meta_pixel"' not in response.content

        event.settings.tracking_scripts_meta_pixel = "9088776652899827"

        response = client.get("/%s/%s/" % (organizer.slug, event.slug), follow=True)

        assert b'name="tracking_scripts_google_analytics"' in response.content
        assert b'name="tracking_scripts_meta_pixel"' in response.content
        assert b"//www.facebook.com/privacy/policy/" in response.content
        assert b"{}).tracking_scripts_meta_pixel ?" in response.content
