"""Copy the live MySQL database into MongoDB (safe to re-run).

    pip install -r requirements-migrate.txt
    python -m scripts.migrate_mysql_to_mongo --dry-run
    python -m scripts.migrate_mysql_to_mongo

Reads MYSQL_* and MONGO_* from .env. Passwords are NOT copied: people sign in with Clerk.
Each old user becomes a "pending" record that links to their Clerk account on first
sign-in when the *verified* Clerk email matches, keeping their role.
"""
import argparse
import json
import os

import mysql.connector
from bson.objectid import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient

from app.db.mongo import ensure_indexes, utcnow

load_dotenv()


def jload(value, default):
    if value is None:
        return default
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        try:
            return json.loads(value)
        except ValueError:
            return default
    return value


def rows(cur, sql):
    cur.execute(sql)
    return cur.fetchall()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    my = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", "") or None,
        database=os.getenv("MYSQL_DATABASE", "car_troubleshooting"),
    )
    cur = my.cursor(dictionary=True)

    users = rows(cur, "SELECT * FROM users ORDER BY id")
    facts = rows(cur, "SELECT * FROM facts ORDER BY display_order, id")
    rules = rows(cur, "SELECT * FROM rules ORDER BY display_order, id")
    taxonomy = rows(cur, "SELECT child, parent FROM taxonomy")
    history = rows(cur, "SELECT * FROM history ORDER BY id")
    audit = rows(cur, "SELECT * FROM audit_log ORDER BY id")
    print(f"MySQL: users={len(users)} facts={len(facts)} rules={len(rules)} "
          f"taxonomy={len(taxonomy)} history={len(history)} audit={len(audit)}")
    if args.dry_run:
        return

    client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    db = client[os.getenv("MONGO_DB_NAME", "car_troubleshooting")]
    ensure_indexes(db)
    now = utcnow()

    # ---- users (no passwords) ----
    id_map, username_of, seen_emails = {}, {}, set()
    for u in users:
        email = (u.get("email") or "").strip()
        email_lower = email.lower() or None
        if email_lower in seen_emails or (email_lower and db.users.find_one(
                {"email_lower": email_lower, "legacy_id": {"$ne": u["id"]}})):
            print(f"  ! duplicate email for user '{u['username']}', not linkable by email")
            email_lower = None
        if email_lower:
            seen_emails.add(email_lower)
        doc = {
            "username": u["username"], "email": email or None, "email_lower": email_lower,
            "role": u.get("role") or "user", "is_active": bool(u.get("is_active", True)),
            "legacy_id": u["id"], "created_at": u.get("created_at") or now, "updated_at": now,
        }
        existing = db.users.find_one({"legacy_id": u["id"]})
        if existing:
            id_map[u["id"]] = existing["_id"]
            db.users.update_one({"_id": existing["_id"]}, {"$set": {"role": doc["role"], "is_active": doc["is_active"]}})
        else:
            doc.update(clerk_user_id=None, image_url=None)
            id_map[u["id"]] = db.users.insert_one(doc).inserted_id
        username_of[u["id"]] = u["username"]

    def mapped(legacy):
        return str(id_map[legacy]) if legacy in id_map else None

    # ---- facts / rules / taxonomy ----
    for f in facts:
        db.facts.replace_one({"id": f["id"]}, {
            "id": f["id"], "description": f["description"], "value": bool(f.get("value")),
            "tags": jload(f.get("tags"), []), "category": f.get("category") or "uncategorized",
            "display_order": f.get("display_order") or 0, "created_by": mapped(f.get("created_by")),
            "created_at": f.get("created_at") or now, "updated_at": f.get("updated_at") or now,
        }, upsert=True)
    for r in rules:
        db.rules.replace_one({"id": r["id"]}, {
            "id": r["id"], "conditions": jload(r.get("conditions"), []), "conclusion": r["conclusion"],
            "certainty": float(r.get("certainty") or 1.0), "explain": r.get("explanation") or "",
            "recommendation": r.get("recommendation") or "", "display_order": r.get("display_order") or 0,
            "created_by": mapped(r.get("created_by")),
            "created_at": r.get("created_at") or now, "updated_at": r.get("updated_at") or now,
        }, upsert=True)
    for t in taxonomy:
        db.taxonomy.replace_one({"child": t["child"]},
                                {"child": t["child"], "parent": t["parent"], "updated_at": now}, upsert=True)

    # ---- history / audit (keyed by legacy_id so re-runs don't duplicate) ----
    for h in history:
        db.history.replace_one({"legacy_id": h["id"]}, {
            "legacy_id": h["id"], "timestamp": h.get("timestamp"),
            "observations": jload(h.get("observations"), {}),
            "expanded_obs": jload(h.get("expanded_obs"), {}),
            "results": jload(h.get("results"), []),
            "user_id": mapped(h.get("user_id")), "username": username_of.get(h.get("user_id")),
            "created_at": h.get("created_at") or now,
        }, upsert=True)
    for a in audit:
        db.audit_log.replace_one({"legacy_id": a["id"]}, {
            "legacy_id": a["id"], "user_id": mapped(a.get("user_id")),
            "username": username_of.get(a.get("user_id")), "action": a["action"],
            "table_name": a.get("table_name"), "record_id": a.get("record_id"),
            "old_value": a.get("old_value") if isinstance(a.get("old_value"), str) else (json.dumps(a["old_value"]) if a.get("old_value") else None),
            "new_value": a.get("new_value") if isinstance(a.get("new_value"), str) else (json.dumps(a["new_value"]) if a.get("new_value") else None),
            "ip_address": a.get("ip_address"), "user_agent": a.get("user_agent"),
            "created_at": a.get("created_at") or now,
        }, upsert=True)

    print("Done. Mongo counts:", {c: db[c].count_documents({}) for c in
                                   ("users", "facts", "rules", "taxonomy", "history", "audit_log")})
    print("Reminder: legacy admin must be re-linked: put their email in ADMIN_EMAILS in .env.")


if __name__ == "__main__":
    main()
