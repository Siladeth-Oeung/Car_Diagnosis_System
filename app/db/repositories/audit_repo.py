import json
from datetime import date, datetime

from app.db.mongo import get_db, to_oid, utcnow


def _serialise(value):
    if value is None:
        return None
    if isinstance(value, dict):
        return {str(k): _serialise(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialise(v) for v in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, (int, float, bool, str)):
        return value
    return str(value)


def _public(doc: dict) -> dict:
    out = dict(doc)
    out["id"] = str(out.pop("_id"))
    return out


def log(user_id, action, table_name, record_id, old_value, new_value,
        ip_address=None, user_agent=None, username=None) -> bool:
    """old/new values are stored as JSON strings, exactly like the MySQL version did."""
    try:
        get_db().audit_log.insert_one(
            {
                "user_id": user_id,
                "username": username,
                "action": action,
                "table_name": table_name,
                "record_id": str(record_id),
                "old_value": json.dumps(_serialise(old_value), ensure_ascii=False) if old_value else None,
                "new_value": json.dumps(_serialise(new_value), ensure_ascii=False) if new_value else None,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "created_at": utcnow(),
            }
        )
        return True
    except Exception as exc:  # auditing must never break the request
        print(f"Audit logging failed: {exc}")
        return False


def list_logs(user_id=None, limit=100) -> list[dict]:
    query = {"user_id": user_id} if user_id else {}
    return [_public(d) for d in get_db().audit_log.find(query).sort("created_at", -1).limit(limit)]


def get(log_id: str):
    oid = to_oid(log_id)
    doc = get_db().audit_log.find_one({"_id": oid}) if oid else None
    return _public(doc) if doc else None


def get_many(log_ids: list[str]) -> list[dict]:
    oids = [o for o in (to_oid(i) for i in log_ids) if o]
    cursor = get_db().audit_log.find({"_id": {"$in": oids}}).sort("created_at", -1)
    return [_public(d) for d in cursor]


def delete_many(log_ids: list[str]) -> int:
    oids = [o for o in (to_oid(i) for i in log_ids) if o]
    return get_db().audit_log.delete_many({"_id": {"$in": oids}}).deleted_count if oids else 0


def clear() -> int:
    return get_db().audit_log.delete_many({}).deleted_count
