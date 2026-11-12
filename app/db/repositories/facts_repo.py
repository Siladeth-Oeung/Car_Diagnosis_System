from app.db.mongo import get_db, natural_key, utcnow


def _public(doc: dict) -> dict:
    """Same keys the old MySQL layer returned (the JSON schema relies on them)."""
    return {
        "id": doc["id"],
        "description": doc.get("description", ""),
        "value": bool(doc.get("value", False)),
        "category": doc.get("category") or "uncategorized",
        "tags": list(doc.get("tags") or []),
    }


def get_all(user_id=None) -> list[dict]:
    query = {"created_by": user_id} if user_id else {}
    facts = [_public(d) for d in get_db().facts.find(query)]
    facts.sort(key=lambda f: natural_key(f["id"]))
    return facts


def get(fid: str):
    doc = get_db().facts.find_one({"id": fid})
    return _public(doc) if doc else None


def save(fact: dict, user_id=None) -> None:
    now = utcnow()
    get_db().facts.update_one(
        {"id": fact["id"]},
        {
            "$set": {
                "description": fact.get("description", ""),
                "value": bool(fact.get("value", False)),
                "tags": list(fact.get("tags", [])),
                "category": fact.get("category", "uncategorized"),
                "updated_at": now,
            },
            "$setOnInsert": {"created_by": user_id, "created_at": now, "display_order": 0},
        },
        upsert=True,
    )


def delete(fid: str) -> None:
    get_db().facts.delete_one({"id": fid})


def count(user_id=None) -> int:
    return get_db().facts.count_documents({"created_by": user_id} if user_id else {})
