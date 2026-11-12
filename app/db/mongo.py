"""Low-level Mongo helpers shared by the repositories."""
import re
from datetime import datetime, timezone

from bson.objectid import ObjectId
from flask import current_app
from pymongo import ASCENDING, DESCENDING


def get_db():
    return current_app.extensions["mongo_db"]


def utcnow() -> datetime:
    """Naive UTC timestamp (what PyMongo returns on read by default)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_oid(value):
    """Return an ObjectId, or None if `value` is not a valid id."""
    try:
        return ObjectId(str(value))
    except Exception:
        return None


def natural_key(identifier: str):
    """f2 < f10 < other-things, like the old natural sort."""
    m = re.match(r"^[A-Za-z_]*?(\d+)$", identifier or "")
    return (0, int(m.group(1)), "") if m else (1, 0, identifier or "")


def ensure_indexes(db) -> None:
    db.facts.create_index([("id", ASCENDING)], unique=True)
    db.rules.create_index([("id", ASCENDING)], unique=True)
    db.taxonomy.create_index([("child", ASCENDING)], unique=True)
    db.history.create_index([("user_id", ASCENDING), ("_id", ASCENDING)])
    db.history.create_index([("legacy_id", ASCENDING)], sparse=True)
    db.audit_log.create_index([("created_at", DESCENDING)])
    db.audit_log.create_index([("legacy_id", ASCENDING)], sparse=True)
    # unique only when the field is a real string (pending users have no clerk id yet)
    db.users.create_index(
        [("clerk_user_id", ASCENDING)],
        unique=True,
        partialFilterExpression={"clerk_user_id": {"$type": "string"}},
    )
    db.users.create_index(
        [("email_lower", ASCENDING)],
        unique=True,
        partialFilterExpression={"email_lower": {"$type": "string"}},
    )
