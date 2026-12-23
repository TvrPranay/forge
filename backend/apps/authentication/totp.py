"""RFC 6238 TOTP and encryption of the shared secret."""
import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote

from cryptography.fernet import Fernet
from django.conf import settings


def _fernet():
    key = hashlib.sha256(f"forge.mfa:{settings.SECRET_KEY}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def new_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode()


def encrypt(secret):
    return _fernet().encrypt(secret.encode()).decode()


def decrypt(token):
    return _fernet().decrypt(token.encode()).decode()


def code_at(secret, step, digits=6):
    mac = hmac.new(base64.b32decode(secret), struct.pack(">Q", step), hashlib.sha1).digest()
    offset = mac[-1] & 15
    number = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(number % 10**digits).zfill(digits)


def matching_step(secret, code, after=0, now=None):
    """Return the accepted time step (+/- 1) or None. Steps at or before `after` are replays."""
    current = int((now or time.time()) // 30)
    for step in (current - 1, current, current + 1):
        if step > after and hmac.compare_digest(code_at(secret, step), str(code)):
            return step
    return None


def otpauth_uri(secret, email):
    return f"otpauth://totp/{quote('FORGE 2027:' + email)}?secret={secret}&issuer=FORGE%202027"
