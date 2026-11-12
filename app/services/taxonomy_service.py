from app.db.repositories import facts_repo, taxonomy_repo

CATEGORY_HIERARCHY = {
    "electrical_symptom": "electrical_issue",
    "starting_symptom": "starting_issue",
    "running_symptom": "running_issue",
    "fuel_symptom": "fuel_issue",
    "environment_context": "engine_problem",
    "uncategorized": "engine_problem",
    "electrical_issue": "engine_problem",
    "starting_issue": "engine_problem",
    "running_issue": "engine_problem",
    "fuel_issue": "engine_problem",
    "diagnosed_issue": "engine_problem",
}

EMPTY_STATS = {
    "total_facts": 0, "facts_in_taxonomy": 0, "missing_facts": 0,
    "orphaned_facts": 0, "categorized_facts": 0, "uncategorized_facts": 0,
}


def stats() -> dict:
    try:
        facts = facts_repo.get_all()
        taxonomy = taxonomy_repo.get_parent_map()
        if not facts or not taxonomy:
            return dict(EMPTY_STATS)
        fact_ids = {f["id"] for f in facts}
        tax_ids = set(taxonomy)
        return {
            "total_facts": len(fact_ids),
            "facts_in_taxonomy": len(tax_ids & fact_ids),
            "missing_facts": len(fact_ids - tax_ids),
            "orphaned_facts": len(tax_ids - fact_ids),
            "categorized_facts": len([t for t in tax_ids if taxonomy[t] != "uncategorized"]),
            "uncategorized_facts": len([t for t in tax_ids if taxonomy[t] == "uncategorized"]),
        }
    except Exception:
        return dict(EMPTY_STATS)


def sync_fact_category(fact_id: str, category: str, user_id=None) -> None:
    try:
        taxonomy_repo.upsert_edge(fact_id, category, user_id)
        for cat, parent in CATEGORY_HIERARCHY.items():
            taxonomy_repo.upsert_edge(cat, parent, user_id)
    except Exception:
        pass
