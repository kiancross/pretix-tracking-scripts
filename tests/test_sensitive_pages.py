#
# Copyright (C) 2026 Kian Cross
#

import pytest
from django.urls import resolve
from pretix.multidomain import maindomain_urlconf

from pretix_tracking_scripts.signals import _is_sensitive_page

from .utils import TestBase


@pytest.mark.django_db
class TestSensitivePages(TestBase):
    @pytest.mark.parametrize(
        "path, is_sensitive",
        [
            ("/org/event/", False),
            ("/org/event/order/CODE/secret/", True),
            ("/org/event/ticket/CODE/1/secret/", True),
            ("/org/event/stripe/sca/CODE/hash/1/return/", True),
            ("/org/event/checkout/questions/", True),
            ("/org/event/redeem?voucher=CODE", True),
        ],
    )
    def test_is_sensitive_page(self, rf, path, is_sensitive):
        request = rf.get(path)
        request.resolver_match = resolve(request.path, urlconf=maindomain_urlconf)

        assert _is_sensitive_page(request) == is_sensitive

    @pytest.mark.parametrize("is_allowed", [False, True])
    def test_setting(self, client, organizer, event, is_allowed):
        event.settings.tracking_scripts_google_analytics = "123456789101"
        event.settings.tracking_scripts_meta_pixel = "9088776652899827"
        event.settings.tracking_scripts_on_sensitive_pages = is_allowed

        response = client.get(f"/{organizer.slug}/{event.slug}/?voucher=CODE")

        assert response.status_code == 200
        assert (b"www.googletagmanager.com" in response.content) == is_allowed
        assert (b"connect.facebook.net" in response.content) == is_allowed
