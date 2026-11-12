"""Verifies the Clerk session token on every request and maps it to a local user."""
import httpx
from flask import current_app, g, request

from app.db.repositories import users_repo
from app.extensions import get_clerk

from .user import AnonymousUser, CurrentUser

try:  # import path differs between clerk-backend-api versions
    from clerk_backend_api.security.types import AuthenticateRequestOptions
except ImportError:  # pragma: no cover
    from clerk_backend_api.jwks_helpers import AuthenticateRequestOptions


def safe_next(target, default="/"):
    """Only allow same-site relative redirects (prevents open redirects)."""
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return default


def _session_token():
    token = request.cookies.get("__session")
    if token:
        return token
    header = request.headers.get("Authorization", "")
    return header[7:] if header.startswith("Bearer ") else None


def _verify():
    """Returns the verified token payload, or None."""
    token = _session_token()
    if not token:
        return None
    cfg = current_app.config
    options = AuthenticateRequestOptions(
        authorized_parties=cfg["CLERK_AUTHORIZED_PARTIES"] or None,
        jwt_key=cfg["CLERK_JWT_KEY"],
    )
    req = httpx.Request("GET", request.url, headers={"Authorization": f"Bearer {token}"})
    try:
        state = get_clerk().authenticate_request(req, options)
    except Exception as exc:
        current_app.logger.warning("Clerk token check failed: %s", exc)
        return None
    if not state.is_signed_in:
        current_app.logger.info("Clerk rejected session: %s", getattr(state, "reason", None))
        return None
    return state.payload


def _verified(email_obj) -> bool:
    status = getattr(getattr(email_obj, "verification", None), "status", None)
    return str(getattr(status, "value", status)) == "verified"


def _provision(clerk_user_id):
    """First sign-in of this Clerk user: fetch profile and create/link the local record."""
    cu = get_clerk().users.get(user_id=clerk_user_id)
    primary = next(
        (e for e in (cu.email_addresses or []) if e.id == cu.primary_email_address_id),
        (cu.email_addresses or [None])[0],
    )
    email = primary.email_address if primary else None
    username = cu.username or " ".join(p for p in (cu.first_name, cu.last_name) if p) or None
    return users_repo.link_or_create(
        clerk_user_id=clerk_user_id,
        email=email,
        email_verified=_verified(primary) if primary else False,
        username=username,
        image_url=getattr(cu, "image_url", None),
        admin_emails=current_app.config["ADMIN_EMAILS"],
    )


def load_current_user():
    """before_request hook: sets g.current_user (anonymous when not signed in)."""
    g.current_user = AnonymousUser()
    if request.endpoint == "static":
        return
    payload = _verify()
    if not payload:
        return
    clerk_user_id = payload["sub"]
    doc = users_repo.get_by_clerk_id(clerk_user_id)
    if doc is None:
        try:
            doc = _provision(clerk_user_id)
        except Exception as exc:
            current_app.logger.error("Could not provision user %s: %s", clerk_user_id, exc)
            return
    g.current_user = CurrentUser(doc)
