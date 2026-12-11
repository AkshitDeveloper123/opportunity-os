import base64
import hashlib
import hmac
import ipaddress
import json
import socket
from datetime import UTC, datetime, timedelta
from urllib.parse import urlparse

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import get_settings

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _ph.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def create_session_token(user_id: str, role: str) -> str:
    """Create an HMAC-SHA256 signed session token with explicit expiry."""
    settings = get_settings()
    exp = int((datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours)).timestamp())
    payload = {"sub": user_id, "role": role, "exp": exp}
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64_payload = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(
        settings.session_secret.encode("utf-8"),
        b64_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    b64_sig = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{b64_payload}.{b64_sig}"


def verify_session_token(token: str) -> dict[str, str | int] | None:
    """Verify HMAC signature and expiration; returns claims dict or None."""
    if not token or "." not in token:
        return None
    try:
        b64_payload, b64_sig = token.split(".", 1)
        settings = get_settings()
        expected_sig = hmac.new(
            settings.session_secret.encode("utf-8"),
            b64_payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
        if not hmac.compare_digest(b64_sig, expected_b64):
            return None
        padded = b64_payload + "=" * (-len(b64_payload) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        exp = int(payload.get("exp", 0))
        if exp < int(datetime.now(UTC).timestamp()):
            return None
        return payload
    except Exception:
        return None


def _is_forbidden_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_public_http_url(url: str, resolve_dns: bool = False) -> tuple[bool, str]:
    """Validate user-submitted URLs against SSRF (public http/https hosts only)."""
    if not url or not isinstance(url, str):
        return False, "URL is empty"
    trimmed = url.strip()
    if len(trimmed) > 2048:
        return False, "URL exceeds maximum length"
    try:
        parsed = urlparse(trimmed)
    except Exception:
        return False, "Malformed URL"

    if parsed.scheme not in {"http", "https"}:
        return False, "Only http and https URLs are permitted"
    if not parsed.hostname:
        return False, "Missing hostname"
    if parsed.username or parsed.password:
        return False, "Embedded URL credentials are not allowed"

    host = parsed.hostname.lower().strip(".")
    if host in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        return False, "Local or metadata hostnames are blocked"

    try:
        ip_obj = ipaddress.ip_address(host)
        if _is_forbidden_ip(ip_obj):
            return False, "Private, loopback, or link-local IP addresses are blocked"
    except ValueError:
        pass

    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                addr = info[4][0]
                ip_obj = ipaddress.ip_address(addr.split("%")[0])
                if _is_forbidden_ip(ip_obj):
                    return False, "Target host resolves to a restricted IP address"
        except socket.gaierror:
            return False, "Unable to resolve target hostname"

    return True, trimmed
