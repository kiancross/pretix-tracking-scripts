#
# Copyright (C) 2024 Kian Cross
#

import secrets

from django.dispatch import receiver
from django.template.loader import render_to_string
from django.urls import resolve, reverse
from django.utils.html import escape
from django.utils.translation import gettext_lazy as _
from pretix.base.middleware import add_to_response_csp_via_request
from pretix.control.signals import nav_event_settings
from pretix.presale.cookies import CookieProvider, UsageClass
from pretix.presale.signals import html_head, register_cookie_providers


def _get_google_analytics_measurements_id(event):
    return escape(event.settings.get("tracking_scripts_google_analytics") or "") or None


def _get_meta_pixel_dataset_id(event):
    return escape(event.settings.get("tracking_scripts_meta_pixel") or "") or None


def _is_sensitive_page(request):
    match = request.resolver_match

    # pretix and its payment plugins name these arguments in each address
    # that gives access to an order, such as an order, ticket, or Stripe
    # 3-D Secure page.
    has_order_secret = "secret" in match.kwargs or "hash" in match.kwargs
    is_checkout_page = match.view_name.startswith("presale:event.checkout")
    has_voucher_code = "voucher" in request.GET

    return has_order_secret or is_checkout_page or has_voucher_code


@receiver(nav_event_settings, dispatch_uid="tracking_scripts_nav_event_settings")
def navbar_event_settings(sender, request, **kwargs):
    url = resolve(request.path_info)
    return [
        {
            "label": _("Tracking Scripts"),
            "url": reverse(
                "plugins:pretix_tracking_scripts:settings",
                kwargs={
                    "event": request.event.slug,
                    "organizer": request.organizer.slug,
                },
            ),
            "active": url.namespace == "plugins:pretix_tracking_scripts"
            and url.url_name == "settings",
        }
    ]


@receiver(
    register_cookie_providers, dispatch_uid="tracking_scripts_register_cookie_providers"
)
def register_cookie_providers_signal(sender, **kwargs):
    cookie_providers = []

    if _get_google_analytics_measurements_id(sender):
        cookie_providers.append(
            CookieProvider(
                identifier="tracking_scripts_google_analytics",
                provider_name="Google Analytics",
                usage_classes=[UsageClass.ANALYTICS],
                privacy_url="https://policies.google.com/technologies/partner-sites",
            )
        )

    if _get_meta_pixel_dataset_id(sender):
        cookie_providers.append(
            CookieProvider(
                identifier="tracking_scripts_meta_pixel",
                provider_name="Meta Pixel",
                usage_classes=[UsageClass.MARKETING],
                privacy_url="https://www.facebook.com/privacy/policy/",
            )
        )

    return cookie_providers


@receiver(html_head, dispatch_uid="tracking_scripts_html_head")
def html_head_signal(sender, request, **kwargs):
    # pretix sets this flag on pages that ask for payment details. PCI DSS
    # requires every script on such a page to be authorised and listed, so
    # pretix asks plugins to add no script that the payment does not need.
    is_payment_page = getattr(request, "pci_dss_payment_page", False)
    is_allowed_on_payment_pages = sender.settings.get(
        "tracking_scripts_on_payment_pages", as_type=bool, default=False
    )

    if is_payment_page and not is_allowed_on_payment_pages:
        return ""

    # Google and Meta receive each page's address, and anyone with the
    # address of an order page can open the order. A voucher link holds a
    # code that anyone can redeem.
    is_allowed_on_sensitive_pages = sender.settings.get(
        "tracking_scripts_on_sensitive_pages", as_type=bool, default=False
    )

    if _is_sensitive_page(request) and not is_allowed_on_sensitive_pages:
        return ""

    header_content = []
    nonce = secrets.token_urlsafe()
    nonce_source = f"'nonce-{nonce}'"

    measurements_id = _get_google_analytics_measurements_id(sender)

    if measurements_id:
        header_content.append(
            render_to_string(
                "pretix_tracking_scripts/google_analytics.html",
                {"nonce": nonce, "measurements_id": measurements_id},
            )
        )

        add_to_response_csp_via_request(
            request,
            {
                "script-src": [nonce_source],
                "connect-src": [
                    "https://*.google-analytics.com",
                    "https://*.analytics.google.com",
                    "www.googletagmanager.com",
                ],
                "img-src": [
                    "https://*.google-analytics.com",
                    "www.googletagmanager.com",
                ],
            },
        )

    dataset_id = _get_meta_pixel_dataset_id(sender)

    if dataset_id:
        header_content.append(
            render_to_string(
                "pretix_tracking_scripts/meta_pixel.html",
                {"nonce": nonce, "dataset_id": dataset_id},
            )
        )

        add_to_response_csp_via_request(
            request,
            {
                "script-src": [nonce_source, "https://connect.facebook.net"],
                "connect-src": ["https://www.facebook.com/tr/"],
                "img-src": ["https://www.facebook.com"],
                "frame-src": ["https://www.facebook.com"],
            },
        )

    return "\n".join(header_content)
