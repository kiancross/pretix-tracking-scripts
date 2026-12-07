#
# Copyright (C) 2026 Kian Cross
#

import time
from contextlib import contextmanager
from urllib.parse import parse_qs, urlsplit

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

GOOGLE_ANALYTICS_ID = "G-0000000000"
META_PIXEL_ID = "1234567890123456"

GOOGLE_ANALYTICS_SCRIPT_URL = (
    f"https://www.googletagmanager.com/gtag/js?id={GOOGLE_ANALYTICS_ID}"
)
META_PIXEL_SCRIPT_URL = "https://connect.facebook.net/en_US/fbevents.js"
SCRIPT_URLS = [GOOGLE_ANALYTICS_SCRIPT_URL, META_PIXEL_SCRIPT_URL]
GOOGLE_DIAGNOSTICS_PATHS = ["/a", "/td"]

# fbevents.js holds back every event until a configuration script for the
# pixel, which it fetches from Meta, has run. The stub below stands in for
# that script, so that fbevents.js sends its events to the routes in
# `TrackingBrowser`, which record them.
META_PIXEL_CONFIG_STUB = (
    f'fbq.registerPlugin("config:{META_PIXEL_ID}", {{'
    f"__fbEventsPlugin: 1, plugin: function (fbq, instance) {{"
    f'instance.configLoaded("{META_PIXEL_ID}"); }} }});'
)

REPORT_CSP_VIOLATIONS = """
document.addEventListener("securitypolicyviolation", function (event) {
    window.reportCspViolation(event.violatedDirective + " " + event.blockedURI);
});
"""

REQUEST_TIMEOUT = 15
SETTLE_TIME = 1


def label_of(url):
    """
    Returns a short name for a request to Google or Meta, such as "Google
    Analytics page_view", or the URL itself if the request is not one that
    the tests expect.
    """

    parts = urlsplit(url)
    query = parse_qs(parts.query)

    if url == GOOGLE_ANALYTICS_SCRIPT_URL:
        return "Google Analytics script"

    if url == META_PIXEL_SCRIPT_URL:
        return "Meta Pixel script"

    is_google_analytics_hit = (
        parts.hostname.endswith(".google-analytics.com") and parts.path == "/g/collect"
    )

    if is_google_analytics_hit:
        return f"Google Analytics {query['en'][0]}"

    if url.startswith("https://connect.facebook.net/signals/config/"):
        return "Meta Pixel configuration"

    if url.startswith("https://www.facebook.com/tr/"):
        return f"Meta Pixel {query['ev'][0]}"

    return url


class TrackingBrowser:
    """
    A Chromium page that lets through only requests to the live server and
    the downloads of the two tracking scripts. It records every other
    request and answers it itself, so that no tracking hit leaves the
    machine.
    """

    def __init__(self, context, live_server_url):
        self.live_server_url = live_server_url
        self.request_labels = []
        self.csp_violations = []
        self.failed_downloads = []

        context.route("**/*", self.route_request)
        context.expose_function("reportCspViolation", self.record_csp_violation)
        context.add_init_script(REPORT_CSP_VIOLATIONS)

        self.page = context.new_page()
        self.page.on("console", self.record_csp_message)
        self.page.on("requestfailed", self.record_failed_download)

    def route_request(self, route):
        url = route.request.url
        parts = urlsplit(url)

        if parts.hostname == urlsplit(self.live_server_url).hostname:
            route.continue_()
            return

        # Google's script sends a diagnostics request on some page loads,
        # chosen at random. The route answers it without recording it, so
        # that the tests give the same result on every run.
        is_google_diagnostics = (
            parts.hostname == "www.googletagmanager.com"
            and parts.path in GOOGLE_DIAGNOSTICS_PATHS
        )

        if is_google_diagnostics:
            route.fulfill(status=204)
            return

        self.request_labels.append(label_of(url))

        if url in SCRIPT_URLS:
            route.continue_()
            return

        if label_of(url) == "Meta Pixel configuration":
            route.fulfill(
                content_type="application/javascript",
                body=META_PIXEL_CONFIG_STUB,
            )
            return

        route.fulfill(status=204)

    def record_csp_violation(self, description):
        self.csp_violations.append(description)

    def record_csp_message(self, message):
        if "Content Security Policy" in message.text:
            self.csp_violations.append(message.text)

    def record_failed_download(self, request):
        if request.url in SCRIPT_URLS:
            self.failed_downloads.append(request.url)

    def visit(self, path):
        self.page.goto(self.live_server_url + path, wait_until="networkidle")

    def consent_to(self, provider_identifier):
        self.page.click("#cookie-consent-details summary")
        self.page.check(f'input[name="{provider_identifier}"]')
        self.page.click("#cookie-consent-button-no")

    def wait_for_requests(self, expected_labels):
        """
        Returns the labels of the requests made since the last call, sorted,
        once they match expected_labels or after REQUEST_TIMEOUT seconds. It
        waits SETTLE_TIME seconds more after a match, so that a request
        beyond those expected shows up.
        """

        deadline = time.monotonic() + REQUEST_TIMEOUT

        while sorted(self.request_labels) != sorted(expected_labels):
            if time.monotonic() > deadline:
                break

            self.page.wait_for_timeout(100)

        self.page.wait_for_timeout(SETTLE_TIME * 1000)

        if len(self.failed_downloads) > 0:
            pytest.skip(f"could not download {self.failed_downloads[0]}")

        request_labels = sorted(self.request_labels)
        self.request_labels.clear()
        return request_labels


@contextmanager
def tracking_browser(live_server_url):
    # Chromium resolves only the live server and the hosts of the two
    # scripts, so that a request the routes miss fails instead of reaching
    # Google or Meta.
    host_resolver_rules = (
        "MAP * ~NOTFOUND, EXCLUDE localhost, "
        "EXCLUDE www.googletagmanager.com, EXCLUDE connect.facebook.net"
    )

    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch(
                args=[f"--host-resolver-rules={host_resolver_rules}"]
            )

        except sync_api.Error as error:
            pytest.skip(f"Chromium did not start: {error.message}")

        yield TrackingBrowser(browser.new_context(), live_server_url)
        browser.close()
