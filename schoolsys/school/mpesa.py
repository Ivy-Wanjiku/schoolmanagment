"""Safaricom Daraja: STK push and status query."""
import base64
import json
from datetime import datetime
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from django.conf import settings


def _call(path, headers, body=None):
    data = json.dumps(body).encode() if body else None
    req = Request(settings.MPESA_BASE_URL + path, data=data,
                  headers={"Content-Type": "application/json", **headers})
    with urlopen(req, timeout=30) as res:
        return json.load(res)


def _auth():
    basic = base64.b64encode(
        f"{settings.MPESA_CONSUMER_KEY}:{settings.MPESA_CONSUMER_SECRET}".encode()).decode()
    token = _call("/oauth/v1/generate?grant_type=client_credentials",
                  {"Authorization": f"Basic {basic}"})["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _password():
    stamp = datetime.now(ZoneInfo("Africa/Nairobi")).strftime("%Y%m%d%H%M%S")
    raw = settings.MPESA_SHORTCODE + settings.MPESA_PASSKEY + stamp
    return {"BusinessShortCode": settings.MPESA_SHORTCODE, "Timestamp": stamp,
            "Password": base64.b64encode(raw.encode()).decode()}


def stk_push(phone, amount, reference):
    return _call("/mpesa/stkpush/v1/processrequest", _auth(), {
        **_password(), "TransactionType": "CustomerPayBillOnline", "Amount": int(amount),
        "PartyA": phone, "PartyB": settings.MPESA_SHORTCODE, "PhoneNumber": phone,
        "CallBackURL": settings.MPESA_CALLBACK_URL, "AccountReference": reference[:12],
        "TransactionDesc": "School",
    })


def is_paid(checkout_request_id):
    res = _call("/mpesa/stkpushquery/v1/query", _auth(),
                {**_password(), "CheckoutRequestID": checkout_request_id})
    return str(res.get("ResultCode")) == "0"
