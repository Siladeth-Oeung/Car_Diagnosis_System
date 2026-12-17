from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from jsonschema import ValidationError, validate

from app.auth import admin_required, expert_or_admin_required, login_required
from app.db.repositories import facts_repo, taxonomy_repo
from app.schemas import facts_array_schema
from app.services import audit, taxonomy_service

bp = Blueprint("facts", __name__)


def _form_fact(fid):
    tags = [t.strip().strip("\"'") for t in (request.form.get("tags") or "").split(",") if t.strip()]
    return {
        "id": fid,
        "description": (request.form.get("description") or "").strip(),
        "value": request.form.get("value") == "on",
        "tags": [t for t in tags if t],
        "category": request.form.get("category", "uncategorized"),
    }


def _categories():
    cats = {f.get("category") for f in facts_repo.get_all() if f.get("category")}
    cats.add("uncategorized")
    return sorted(cats)


def _form(mode, fact):
    return render_template("facts/form.html", mode=mode, fact=fact, categories=_categories())


@bp.get("/facts")
@admin_required
def facts_list():
    return render_template("facts/list.html", facts=facts_repo.get_all())


@bp.route("/facts/new", methods=["GET", "POST"])
@expert_or_admin_required
def facts_new():
    if request.method == "POST":
        fid = (request.form.get("id") or "").strip()
        item = _form_fact(fid)

        if not fid:
            flash("ត្រូវការ ID", "danger")
            return _form("new", item)
        if facts_repo.get(fid):
            flash(f"Fact ID '{fid}' មានរួចហើយ", "danger")
            return _form("new", item)

        try:
            validate(facts_repo.get_all() + [item], facts_array_schema)
        except ValidationError as e:
            flash(f"កំហុសផ្ទៀងផ្ទាត់: {e.message}", "danger")
            return _form("new", item)

        facts_repo.save(item, g.current_user.id)
        audit.record("CREATE", "facts", fid, None, item)
        taxonomy_service.sync_fact_category(fid, item["category"], g.current_user.id)
        flash(f"បានបង្កើត Fact '{fid}' ជាមួយ category '{item['category']}'", "success")
        return redirect(url_for("facts.facts_list"))

    return _form("new", None)


@bp.route("/facts/<fid>/edit", methods=["GET", "POST"])
@expert_or_admin_required
def facts_edit(fid):
    fact = facts_repo.get(fid)
    if not fact:
        flash("រកមិនឃើញ Fact", "warning")
        return redirect(url_for("facts.facts_list"))

    if request.method == "POST":
        updated = _form_fact(fid)
        try:
            validate([updated if f["id"] == fid else f for f in facts_repo.get_all()], facts_array_schema)
        except ValidationError as e:
            flash(f"កំហុសផ្ទៀងផ្ទាត់: {e.message}", "danger")
            return _form("edit", updated)

        facts_repo.save(updated, g.current_user.id)
        audit.record("UPDATE", "facts", fid, fact, updated)
        if updated["category"] != fact.get("category"):
            taxonomy_service.sync_fact_category(fid, updated["category"], g.current_user.id)
        flash(f"បានធ្វើបច្ចុប្បន្នភាព Fact '{fid}' ជាមួយ category '{updated['category']}'", "success")
        return redirect(url_for("facts.facts_list"))

    return _form("edit", fact)


@bp.post("/facts/<fid>/delete")
@admin_required
def facts_delete(fid):
    old = facts_repo.get(fid)
    facts_repo.delete(fid)
    taxonomy_repo.delete_edge(fid)
    if old:
        audit.record("DELETE", "facts", fid, old, None)
    flash(f"បានលុប Fact '{fid}' ពី facts និង taxonomy", "success")
    return redirect(url_for("facts.facts_list"))


@bp.route("/facts/toggle/<fid>", methods=["POST"])
@admin_required
def facts_toggle(fid):
    try:
        fact = facts_repo.get(fid)
        if not fact:
            flash(f'រកមិនឃើញ Fact "{fid}"', "error")
        else:
            old = dict(fact)
            fact["value"] = not fact["value"]
            facts_repo.save(fact, g.current_user.id)
            audit.record("UPDATE", "facts", fid, old, fact)
            flash(f'បានធ្វើបច្ចុប្បន្នភាព Fact "{fid}" ទៅ {fact["value"]}', "success")
    except Exception as e:
        flash(f"កំហុសក្នុងការប្តូរ Fact: {e}", "danger")
    return redirect(url_for("facts.facts_list"))