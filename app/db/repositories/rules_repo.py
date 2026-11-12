from app.db.mongo import get_db, natural_key, utcnow


def _public(doc: dict) -> dict:
    rule = {
        "id": doc["id"],
        "conclusion": doc.get("conclusion", ""),
        "certainty": float(doc.get("certainty", 1.0)),
        "explain": doc.get("explain", "") or "",
        "recommendation": doc.get("recommendation", "") or "",
        "conditions": list(doc.get("conditions") or []),
    }
    if doc.get("severity"):
        rule["severity"] = doc["severity"]
    return rule


def _normalise_certainty(value) -> float:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.8
    if value > 1:
        value /= 100.0
    return round(max(0.0, min(1.0, value)), 3)


def get_all(user_id=None) -> list[dict]:
    query = {"created_by": user_id} if user_id else {}
    rules = [_public(d) for d in get_db().rules.find(query)]
    rules.sort(key=lambda r: natural_key(r["id"]))
    return rules


def get(rid: str):
    doc = get_db().rules.find_one({"id": rid})
    return _public(doc) if doc else None


def save(rule: dict, user_id=None) -> None:
    now = utcnow()
    get_db().rules.update_one(
        {"id": rule["id"]},
        {
            "$set": {
                "conditions": list(rule.get("conditions", [])),
                "conclusion": rule.get("conclusion", ""),
                "certainty": _normalise_certainty(rule.get("certainty", 0.8)),
                "explain": rule.get("explain") or rule.get("explanation") or "",
                "recommendation": rule.get("recommendation", ""),
                "updated_at": now,
            },
            "$setOnInsert": {"created_by": user_id, "created_at": now, "display_order": 0},
        },
        upsert=True,
    )


def delete(rid: str) -> None:
    get_db().rules.delete_one({"id": rid})


def count(user_id=None) -> int:
    return get_db().rules.count_documents({"created_by": user_id} if user_id else {})
