"""Load data/seed/*.json into MongoDB.   python -m scripts.seed_db [--force]

Default: only inserts what is missing. --force overwrites existing facts/rules/taxonomy.
"""
import argparse
import json
from pathlib import Path

from app import create_app
from app.db.repositories import facts_repo, rules_repo, taxonomy_repo

SEED = Path(__file__).resolve().parent.parent / "data" / "seed"


def load(name):
    with open(SEED / f"{name}.json", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite existing records")
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        added = {"facts": 0, "rules": 0, "taxonomy": 0}
        for fact in load("facts"):
            if args.force or not facts_repo.get(fact["id"]):
                facts_repo.save(fact)
                added["facts"] += 1
        for rule in load("rules"):
            if args.force or not rules_repo.get(rule["id"]):
                rules_repo.save(rule)
                added["rules"] += 1
        existing = taxonomy_repo.get_parent_map()
        for child, parent in load("taxonomy")["parent"].items():
            if args.force or child not in existing:
                taxonomy_repo.upsert_edge(child, parent)
                added["taxonomy"] += 1
    print("Seeded:", added)


if __name__ == "__main__":
    main()
