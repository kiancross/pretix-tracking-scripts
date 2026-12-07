#
# Copyright (C) 2026 Kian Cross
#

import pytest

from .browser import GOOGLE_ANALYTICS_ID, META_PIXEL_ID, tracking_browser
from .utils import TestBase


@pytest.mark.django_db(transaction=True)
class TestBrowser(TestBase):
    def test_google_analytics_consent(self, live_server, organizer, event):
        """
        Check that Google Analytics sends nothing before the visitor consents,
        and a page view on the page where the visitor consents and on each
        page after it.
        """

        organizer.settings.cookie_consent = True
        event.settings.tracking_scripts_google_analytics = GOOGLE_ANALYTICS_ID

        with tracking_browser(live_server.url) as browser:
            browser.visit("/TO/TE/")
            assert browser.wait_for_requests([]) == []

            browser.consent_to("tracking_scripts_google_analytics")
            assert browser.wait_for_requests(
                ["Google Analytics script", "Google Analytics page_view"]
            ) == ["Google Analytics page_view", "Google Analytics script"]

            browser.visit("/TO/TE/")
            assert browser.wait_for_requests(
                ["Google Analytics script", "Google Analytics page_view"]
            ) == ["Google Analytics page_view", "Google Analytics script"]

            assert browser.csp_violations == []

    def test_meta_pixel_consent(self, live_server, organizer, event):
        """
        Check that the Meta Pixel sends nothing before the visitor consents to
        it, and a PageView event on the page where the visitor consents and on
        each page after it. The visitor does not consent to Google Analytics.
        """

        organizer.settings.cookie_consent = True
        event.settings.tracking_scripts_google_analytics = GOOGLE_ANALYTICS_ID
        event.settings.tracking_scripts_meta_pixel = META_PIXEL_ID

        with tracking_browser(live_server.url) as browser:
            browser.visit("/TO/TE/")
            assert browser.wait_for_requests([]) == []

            browser.consent_to("tracking_scripts_meta_pixel")
            assert browser.wait_for_requests(
                [
                    "Meta Pixel script",
                    "Meta Pixel configuration",
                    "Meta Pixel PageView",
                ]
            ) == [
                "Meta Pixel PageView",
                "Meta Pixel configuration",
                "Meta Pixel script",
            ]

            browser.visit("/TO/TE/")
            assert browser.wait_for_requests(
                [
                    "Meta Pixel script",
                    "Meta Pixel configuration",
                    "Meta Pixel PageView",
                ]
            ) == [
                "Meta Pixel PageView",
                "Meta Pixel configuration",
                "Meta Pixel script",
            ]

            assert browser.csp_violations == []

    def test_cookie_dialog_off(self, live_server, organizer, event):
        """
        Check that both scripts send a page view to every visitor when the
        organiser has turned off pretix's cookie dialog.
        """

        organizer.settings.cookie_consent = False
        event.settings.tracking_scripts_google_analytics = GOOGLE_ANALYTICS_ID
        event.settings.tracking_scripts_meta_pixel = META_PIXEL_ID

        with tracking_browser(live_server.url) as browser:
            browser.visit("/TO/TE/")
            assert browser.wait_for_requests(
                [
                    "Google Analytics script",
                    "Google Analytics page_view",
                    "Meta Pixel script",
                    "Meta Pixel configuration",
                    "Meta Pixel PageView",
                ]
            ) == [
                "Google Analytics page_view",
                "Google Analytics script",
                "Meta Pixel PageView",
                "Meta Pixel configuration",
                "Meta Pixel script",
            ]

            assert browser.csp_violations == []

    def test_google_analytics_slow_consent(self, live_server, organizer, event):
        """
        Check that Google Analytics sends a page view on a return visit when
        pretix's cookie consent script runs after Google's script would have
        run, as it can when the browser has Google's script cached.
        """

        organizer.settings.cookie_consent = True
        event.settings.tracking_scripts_google_analytics = GOOGLE_ANALYTICS_ID

        with tracking_browser(live_server.url) as browser:
            browser.visit("/TO/TE/")
            browser.consent_to("tracking_scripts_google_analytics")
            browser.wait_for_requests(
                ["Google Analytics script", "Google Analytics page_view"]
            )

            held_routes = []
            browser.page.route(
                "**/cookieconsent.js", lambda route: held_routes.append(route)
            )
            browser.page.goto(live_server.url + "/TO/TE/", wait_until="commit")
            browser.page.wait_for_timeout(3000)

            for route in held_routes:
                route.continue_()

            assert browser.wait_for_requests(
                ["Google Analytics script", "Google Analytics page_view"]
            ) == ["Google Analytics page_view", "Google Analytics script"]

            assert browser.csp_violations == []
