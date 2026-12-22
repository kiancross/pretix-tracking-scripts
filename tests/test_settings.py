#
# Copyright (C) 2025 Kian Cross
#

import pytest

from .utils import TestBase


@pytest.mark.django_db
class TestSettings(TestBase):
    def test_load_then_submit_then_load(
        self, client, organizer, event, admin_user, team
    ):
        client.login(email="foo@example.com", password="bar")

        response = client.get(
            f"/control/event/{organizer.slug}/{event.slug}/settings/tracking-scripts/"
        )

        assert response.status_code == 200
        assert b"Tracking Scripts" in response.content

        response = client.post(
            f"/control/event/{organizer.slug}/{event.slug}/settings/tracking-scripts/",
            {
                "tracking_scripts_google_analytics": "123456789101",
                "tracking_scripts_meta_pixel": "23982392328293823967",
                "tracking_scripts_on_payment_pages": "on",
                "tracking_scripts_on_sensitive_pages": "on",
            },
            follow=True,
        )

        assert response.status_code == 200
        assert b"Your changes have been saved." in response.content
        assert event.settings.tracking_scripts_google_analytics == "123456789101"
        assert event.settings.tracking_scripts_meta_pixel == "23982392328293823967"
        assert event.settings.get("tracking_scripts_on_payment_pages", as_type=bool)
        assert event.settings.get("tracking_scripts_on_sensitive_pages", as_type=bool)

        response = client.get(
            f"/control/event/{organizer.slug}/{event.slug}/settings/tracking-scripts/"
        )

        assert response.status_code == 200
        assert b"Tracking Scripts" in response.content

    def test_plugins_page(self, client, organizer, event, admin_user, team):
        client.login(email="foo@example.com", password="bar")

        response = client.get(
            f"/control/event/{organizer.slug}/{event.slug}/settings/plugins"
        )

        assert response.status_code == 200
        assert b"pretix Tracking Scripts" in response.content
