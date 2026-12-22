#
# Copyright (C) 2026 Kian Cross
#

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from django_scopes import scopes_disabled
from pretix.base.models import Order

from .utils import TestBase


@pytest.mark.django_db
class TestPaymentPages(TestBase):
    @pytest.fixture()
    @scopes_disabled()
    def order(self, organizer, event):
        return Order.objects.create(
            event=event,
            email="buyer@example.com",
            status=Order.STATUS_PENDING,
            datetime=timezone.now(),
            expires=timezone.now() + timedelta(days=10),
            total=Decimal("23.00"),
            sales_channel=organizer.sales_channels.get(identifier="web"),
            locale="en",
        )

    def test_scripts_left_off(self, client, organizer, event, order):
        event.settings.tracking_scripts_google_analytics = "123456789101"
        event.settings.tracking_scripts_meta_pixel = "9088776652899827"

        # Allow the scripts on order pages, so that only the payment check
        # can omit them.
        event.settings.tracking_scripts_on_sensitive_pages = True

        response = client.get(
            "/%s/%s/order/%s/%s/pay/change"
            % (organizer.slug, event.slug, order.code, order.secret)
        )

        assert response.status_code == 200
        assert b"https://www.googletagmanager.com/gtm.js" not in response.content
        assert b"https://connect.facebook.net/en_US/fbevents.js" not in response.content
        assert "www.googletagmanager.com" not in response["Content-Security-Policy"]
        assert "https://connect.facebook.net" not in response["Content-Security-Policy"]

    def test_scripts_added_when_allowed(self, client, organizer, event, order):
        event.settings.tracking_scripts_google_analytics = "123456789101"
        event.settings.tracking_scripts_meta_pixel = "9088776652899827"

        # This is both a payment and sensitive page, so it needs both settings.
        event.settings.tracking_scripts_on_payment_pages = True
        event.settings.tracking_scripts_on_sensitive_pages = True

        response = client.get(
            "/%s/%s/order/%s/%s/pay/change"
            % (organizer.slug, event.slug, order.code, order.secret)
        )

        assert response.status_code == 200
        assert b"https://www.googletagmanager.com/gtm.js" in response.content
        assert b"https://connect.facebook.net/en_US/fbevents.js" in response.content
        assert "www.googletagmanager.com" in response["Content-Security-Policy"]
        assert "https://connect.facebook.net" in response["Content-Security-Policy"]
