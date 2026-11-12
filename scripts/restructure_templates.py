"""Move your old flat templates/ into feature folders and fix endpoint names.

    python -m scripts.restructure_templates OLD_TEMPLATES_DIR --dry-run
    python -m scripts.restructure_templates OLD_TEMPLATES_DIR

* url_for('facts_list')            -> url_for('facts.facts_list')
* request.endpoint == 'facts_list' -> request.endpoint == 'facts.facts_list'
* files are copied to app/templates/<feature>/..., your old folder is left untouched
* login/register/profile are NOT copied: the new Clerk versions replace them
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NEW_DIR = ROOT / "app" / "templates"

ENDPOINTS = {
    "main": ["home", "dashboard", "readme", "debug_stats"],
    "auth": [],  # handled in ALIASES below
    "facts": ["facts_list", "facts_new", "facts_edit", "facts_delete", "facts_toggle"],
    "rules": ["rules_list", "rules_new", "rules_edit", "rules_delete"],
    "taxonomy": ["taxonomy_view", "taxonomy_add_missing_facts", "taxonomy_add_rule_conclusions",
                 "taxonomy_save", "update_fact_category", "sync_all_categories"],
    "inference": ["infer", "reset_inference"],
    "history": ["history_list", "history_detail", "delete_history"],
    "admin": ["admin_users", "admin_update_user_role", "admin_add_user", "admin_toggle_user_status",
              "admin_edit_user", "admin_delete_user", "delete_audit_log", "delete_audit_logs_batch",
              "export_audit_log", "export_audit_logs_batch", "clear_all_audit_logs"],
}
ENDPOINT_MAP = {name: f"{bp}.{name}" for bp, names in ENDPOINTS.items() for name in names}
ENDPOINT_MAP.update({  # renamed / merged endpoints
    "login": "auth.sign_in", "register": "auth.sign_up", "logout": "auth.sign_out",
    "profile": "auth.profile", "update_profile": "auth.profile",
    "upload_profile_picture": "auth.profile", "remove_profile_picture": "auth.profile",
})

FILE_MAP = {
    "admin_users.html": "admin/users.html",
    "fact_form.html": "facts/form.html",
    "facts_list.html": "facts/list.html",
    "history_detail.html": "history/detail.html",
    "history_list.html": "history/list.html",
    "home.html": "main/home.html",
    "infer.html": "inference/infer.html",
    "README.html": "main/readme.html",
    "rule_form.html": "rules/form.html",
    "rules_list.html": "rules/list.html",
    "taxonomy.html": "taxonomy/taxonomy.html",
    "base.html": "base.html",
}
SKIP = {"login.html", "register.html", "profile.html"}  # replaced by Clerk pages

URL_FOR = re.compile(r"""(url_for\(\s*)(['"])([A-Za-z_]\w*)\2""")
ENDPOINT_TAG = re.compile(r"request\.endpoint[^%}]*")
QUOTED = re.compile(r"""(['"])([A-Za-z_]\w*)\1""")
WATCH = ("profile_picture", "b64encode", "current_user.id")


def rewrite_text(text: str):
    """Returns (new_text, warnings)."""
    warnings = []

    def fix_url_for(m):
        name = m.group(3)
        if name == "static" or "." in name:
            return m.group(0)
        if name in ENDPOINT_MAP:
            return f"{m.group(1)}{m.group(2)}{ENDPOINT_MAP[name]}{m.group(2)}"
        warnings.append(f"unknown endpoint in url_for: {name}")
        return m.group(0)

    text = URL_FOR.sub(fix_url_for, text)

    def fix_endpoint_cmp(m):
        return QUOTED.sub(
            lambda q: f"{q.group(1)}{ENDPOINT_MAP.get(q.group(2), q.group(2))}{q.group(1)}", m.group(0)
        )

    text = ENDPOINT_TAG.sub(fix_endpoint_cmp, text)
    return text, warnings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("old_dir", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.old_dir.is_dir():
        sys.exit(f"Not a folder: {args.old_dir}")

    for src in sorted(args.old_dir.glob("*.html")):
        if src.name in SKIP:
            print(f"skip   {src.name}  (replaced by Clerk page)")
            continue
        rel = FILE_MAP.get(src.name)
        if rel is None:
            rel = src.name
            print(f"?      {src.name} has no mapping, copied to templates root")
        text, warnings = rewrite_text(src.read_text(encoding="utf-8"))
        notes = [w for w in warnings] + [f"review manually: uses {w}" for w in WATCH if w in text]
        print(f"{'would copy' if args.dry_run else 'copy'}  {src.name} -> {rel}")
        for n in notes:
            print(f"         ! {n}")
        if not args.dry_run:
            dest = NEW_DIR / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
