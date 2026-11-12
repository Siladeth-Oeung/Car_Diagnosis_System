"""Local user records. Identity and passwords live in Clerk; roles live here."""
from pymongo.errors import DuplicateKeyError

from app.db.mongo import get_db, to_oid, utcnow

ROLES = ("admin", "expert", "user")


def _public(doc):
    if not doc:
        return None
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


def get(user_id: str):
    oid = to_oid(user_id)
    return _public(get_db().users.find_one({"_id": oid})) if oid else None


def get_by_clerk_id(clerk_user_id: str):
    return _public(get_db().users.find_one({"clerk_user_id": clerk_user_id}))


def list_all() -> list[dict]:
    return [_public(d) for d in get_db().users.find({}).sort("_id", 1)]


def count() -> int:
    return get_db().users.count_documents({})


def link_or_create(clerk_user_id, email, email_verified, username, image_url, admin_emails):
    """First sign-in. Link a pre-registered/migrated record by *verified* email, else create."""
    users = get_db().users
    email_lower = email.lower() if email else None
    now = utcnow()

    if email_lower and email_verified:
        pending = users.find_one_and_update(
            {"email_lower": email_lower, "clerk_user_id": None},
            {"$set": {"clerk_user_id": clerk_user_id, "image_url": image_url, "updated_at": now}},
            return_document=True,
        )
        if pending:
            return _public(pending)

    role = "admin" if (email_lower and email_verified and email_lower in admin_emails) else "user"
    doc = {
        "clerk_user_id": clerk_user_id,
        "username": username or (email.split("@")[0] if email else "user"),
        "email": email,
        "email_lower": email_lower,
        "role": role,
        "is_active": True,
        "image_url": image_url,
        "created_at": now,
        "updated_at": now,
    }
    try:
        doc["_id"] = users.insert_one(doc).inserted_id
    except DuplicateKeyError:  # two first requests raced, or another account owns this email
        existing = users.find_one({"clerk_user_id": clerk_user_id})
        if existing:
            return _public(existing)
        doc.pop("email_lower", None)  # keep the account, drop the clashing email key
        doc["_id"] = users.insert_one(doc).inserted_id
    return _public(doc)


def create_pending(username, email, role="user"):
    """Admin pre-registers an email; the role is applied when that person signs up."""
    doc = {
        "clerk_user_id": None,
        "username": username,
        "email": email,
        "email_lower": email.lower(),
        "role": role,
        "is_active": True,
        "image_url": None,
        "created_at": utcnow(),
        "updated_at": utcnow(),
    }
    return str(get_db().users.insert_one(doc).inserted_id)


def _update(user_id: str, fields: dict) -> bool:
    oid = to_oid(user_id)
    if not oid:
        return False
    fields["updated_at"] = utcnow()
    return get_db().users.update_one({"_id": oid}, {"$set": fields}).matched_count > 0


def update_role(user_id, role) -> bool:
    return role in ROLES and _update(user_id, {"role": role})


def set_active(user_id, active: bool) -> bool:
    return _update(user_id, {"is_active": bool(active)})


def update_username(user_id, username) -> bool:
    return _update(user_id, {"username": username})


def delete(user_id) -> bool:
    oid = to_oid(user_id)
    return bool(oid) and get_db().users.delete_one({"_id": oid}).deleted_count > 0
