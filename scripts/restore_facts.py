import json
from pathlib import Path

from app import create_app
from app.db.repositories import facts_repo

app = create_app()
with app.app_context():
    data = json.loads(Path("data/seed/facts.json").read_text(encoding="utf-8"))
    for fact in data:
        facts_repo.save(fact, None)
    print(f"Restored {len(data)} facts from facts.json")