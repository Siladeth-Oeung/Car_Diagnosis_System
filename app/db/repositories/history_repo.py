from datetime import datetime

from app.db.mongo import get_db, to_oid, utcnow


def _public(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "timestamp": doc.get("timestamp"),
        "observations": doc.get("observations") or {},
        "expanded_obs": doc.get("expanded_obs") or {},
        "results": doc.get("results") or [],
        "username": doc.get("username"),
        "user_id": doc.get("user_id"),
    }


def get_all(user_id=None) -> list[dict]:
    query = {"user_id": user_id} if user_id else {}
    return [_public(d) for d in get_db().history.find(query).sort("_id", 1)]


def get(hid: str, user_id=None):
    oid = to_oid(hid)
    if oid is None:
        return None
    query = {"_id": oid}
    if user_id:
        query["user_id"] = user_id
    doc = get_db().history.find_one(query)
    return _public(doc) if doc else None


def add(item: dict, user_id=None, username=None) -> str:
    result = get_db().history.insert_one(
        {
            "timestamp": item.get("timestamp") or datetime.now().isoformat(timespec="seconds"),
            "observations": item.get("observations", {}),
            "expanded_obs": item.get("expanded_obs", {}),
            "results": item.get("results", []),
            "user_id": user_id,
            "username": username,
            "created_at": utcnow(),
        }
    )
    return str(result.inserted_id)


def delete(hid: str, user_id=None) -> bool:
    """Delete one entry. When `user_id` is given the entry must belong to that user."""
    oid = to_oid(hid)
    if oid is None:
        return False
    query = {"_id": oid}
    if user_id:
        query["user_id"] = user_id
    return get_db().history.delete_one(query).deleted_count > 0


def count(user_id=None) -> int:
    return get_db().history.count_documents({"user_id": user_id} if user_id else {})
