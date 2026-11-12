from pymongo import DeleteMany, ReplaceOne

from app.db.mongo import get_db, utcnow


def get_parent_map() -> dict:
    return {d["child"]: d["parent"] for d in get_db().taxonomy.find({})}


def get_taxonomy() -> dict:
    """Same shape the old code used: {"parent": {child: parent}}."""
    return {"parent": get_parent_map()}


def save_all(taxonomy: dict, user_id=None) -> None:
    """Replace the whole taxonomy: upsert the new edges first, then drop the rest."""
    parent_map = taxonomy.get("parent", {}) if isinstance(taxonomy, dict) else {}
    now = utcnow()
    ops = [
        ReplaceOne(
            {"child": child},
            {"child": child, "parent": parent, "created_by": user_id, "updated_at": now},
            upsert=True,
        )
        for child, parent in parent_map.items()
    ]
    ops.append(DeleteMany({"child": {"$nin": list(parent_map.keys())}}))
    get_db().taxonomy.bulk_write(ops, ordered=True)


def upsert_edge(child: str, parent: str, user_id=None) -> None:
    now = utcnow()
    get_db().taxonomy.update_one(
        {"child": child},
        {
            "$set": {"parent": parent, "updated_at": now},
            "$setOnInsert": {"created_by": user_id, "created_at": now},
        },
        upsert=True,
    )


def delete_edge(child: str) -> None:
    get_db().taxonomy.delete_one({"child": child})
