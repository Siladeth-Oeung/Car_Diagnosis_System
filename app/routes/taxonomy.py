import json

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.auth import expert_or_admin_required, login_required
from app.db.repositories import facts_repo, rules_repo, taxonomy_repo
from app.services import audit, taxonomy_service

bp = Blueprint("taxonomy", __name__)


@bp.get("/taxonomy")
@login_required
def taxonomy_view():
    parent_map = taxonomy_repo.get_parent_map()
    return render_template(
        "taxonomy/taxonomy.html",
        taxonomy={"parent": parent_map},
        raw_json=json.dumps({"parent": parent_map}, indent=2, ensure_ascii=False),
        stats=taxonomy_service.stats(),
        facts=facts_repo.get_all(),
        fact_ids_in_taxonomy=[fid for fid in parent_map if fid.startswith("f")],
    )


@bp.post("/taxonomy/add_missing_facts")
@expert_or_admin_required
def taxonomy_add_missing_facts():
    try:
        parent_map = taxonomy_repo.get_parent_map()
        added = 0
        for fact in facts_repo.get_all():
            if fact["id"] not in parent_map:
                taxonomy_repo.upsert_edge(fact["id"], "uncategorized", g.current_user.id)
                added += 1
        if added:
            flash(f"បានបន្ថែម facts {added} ទៅ taxonomy", "success")
        else:
            flash("រាល់ facts ទាំងអស់មាននៅក្នុង taxonomy រួចហើយ", "info")
    except Exception as e:
        flash(f"កំហុសក្នុងការបន្ថែម facts ដែលបាត់: {e}", "danger")
    return redirect(url_for("taxonomy.taxonomy_view"))


@bp.post("/taxonomy/add_rule_conclusions")
@expert_or_admin_required
def taxonomy_add_rule_conclusions():
    try:
        parent_map = taxonomy_repo.get_parent_map()
        fact_ids = {f["id"] for f in facts_repo.get_all()}
        added = 0
        for rule in rules_repo.get_all():
            conclusion = rule["conclusion"]
            if conclusion not in fact_ids and conclusion not in parent_map:
                taxonomy_repo.upsert_edge(conclusion, "diagnosed_issue", g.current_user.id)
                added += 1
        if "diagnosed_issue" not in parent_map:
            taxonomy_repo.upsert_edge("diagnosed_issue", "engine_problem", g.current_user.id)
        if added:
            flash(f"បានបន្ថែម rule conclusions {added} ទៅ taxonomy", "success")
        else:
            flash("រាល់ rule conclusions ទាំងអស់មាននៅក្នុង taxonomy រួចហើយ", "info")
    except Exception as e:
        flash(f"កំហុសក្នុងការបន្ថែម rule conclusions: {e}", "danger")
    return redirect(url_for("taxonomy.taxonomy_view"))


@bp.post("/taxonomy")
@expert_or_admin_required
def taxonomy_save():
    raw = request.form.get("raw_json") or "{}"
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("Taxonomy ត្រូវតែជា JSON object (វចនានុក្រម)")
        if "parent" in parsed and not isinstance(parsed["parent"], dict):
            raise ValueError("taxonomy.parent ត្រូវតែជា JSON object (វចនានុក្រម)")
        old = taxonomy_repo.get_taxonomy()
        taxonomy_repo.save_all(parsed, g.current_user.id)
        audit.record("UPDATE", "taxonomy", "all", old, parsed)
        flash("បានរក្សាទុក taxonomy", "success")
    except Exception as e:
        flash(f"មិនអាចរក្សាទុក taxonomy: {e}", "danger")
        return render_template(
            "taxonomy/taxonomy.html",
            taxonomy={"parent": taxonomy_repo.get_parent_map()},
            raw_json=raw,
        )
    return redirect(url_for("taxonomy.taxonomy_view"))


@bp.route("/update_fact_category", methods=["POST"])
@expert_or_admin_required
def update_fact_category():
    try:
        fact_id = request.form.get("fact_id")
        category = request.form.get("category")
        if not fact_id:
            flash("ត្រូវការ Fact ID", "danger")
            return redirect(url_for("taxonomy.taxonomy_view"))

        old_category = taxonomy_repo.get_parent_map().get(fact_id)
        old = {"child": fact_id, "parent": old_category} if old_category else None
        if category:
            taxonomy_repo.upsert_edge(fact_id, category, g.current_user.id)
            audit.record("UPDATE", "taxonomy", fact_id, old, {"child": fact_id, "parent": category})
        else:
            taxonomy_repo.delete_edge(fact_id)
            audit.record("DELETE", "taxonomy", fact_id, old, None)
        flash(f"បានធ្វើបច្ចុប្បន្នភាព category សម្រាប់ fact {fact_id}", "success")
    except Exception as e:
        flash(f"កំហុសក្នុងការធ្វើបច្ចុប្បន្នភាព category: {e}", "danger")
    return redirect(url_for("taxonomy.taxonomy_view"))


@bp.route("/sync_all_categories", methods=["GET", "POST"])
@expert_or_admin_required
def sync_all_categories():
    try:
        facts = facts_repo.get_all()
        for fact in facts:
            taxonomy_service.sync_fact_category(fact["id"], fact.get("category", "uncategorized"), g.current_user.id)
        flash(f"បានសម្របសម្រួល categories សម្រាប់ facts {len(facts)}", "success")
    except Exception as e:
        flash(f"កំហុសក្នុងការសម្របសម្រួល categories: {e}", "danger")
    return redirect(url_for("taxonomy.taxonomy_view"))
