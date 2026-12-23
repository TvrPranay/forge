"""Razorpay REST API. Without keys every call fails loudly; nothing is ever simulated."""
import base64
import hashlib
import hmac
import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework.exceptions import APIException

BASE = "https://api.razorpay.com/v1"


class PaymentsUnavailable(APIException):
    status_code = 503
    default_detail = "Online payment is not available right now. Your details are saved; please try again later."
    default_code = "payments_unavailable"


def configured():
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def _call(path, body=None):
    if not configured():
        raise PaymentsUnavailable()
    auth = base64.b64encode(f"{settings.RAZORPAY_KEY_ID}:{settings.RAZORPAY_KEY_SECRET}".encode()).decode()
    request = Request(BASE + path, data=json.dumps(body).encode() if body else None,
                      headers={"Authorization": f"Basic {auth}", "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=10) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError) as error:
        raise PaymentsUnavailable() from error


def create_order(amount_paise, receipt):
    return _call("/orders", {"amount": amount_paise, "currency": "INR", "receipt": receipt, "payment_capture": 1})


def fetch_payment(payment_id):
    if not payment_id.replace("_", "").isalnum():
        raise ValueError("Invalid payment id")
    return _call(f"/payments/{payment_id}")


def valid_signature(payload: bytes, signature: str, secret: str) -> bool:
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), signature.encode())


def fetch_order_payments(order_id):
    if not order_id.replace("_", "").isalnum():
        raise ValueError("Invalid order id")
    return _call(f"/orders/{order_id}/payments").get("items", [])
