from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from jsonschema import ValidationError, validate

from app.auth import admin_required, expert_or_admin_required, login_required
from app.db.repositories import rules_repo
from app.schemas import rules_array_schema
from app.services import audit

bp = Blueprint("rules", __name__)


def _certainty(raw, fallback=0.8):
    try:
        value = float(raw or "80")
        if value > 1:
            value /= 100.0
        return max(0.0, min(1.0, value))
    except (ValueError, TypeError):
        return fallback


def _form_rule(rid, fallback_certainty=0.8):
    conditions = [c.strip() for c in (request.form.get("conditions") or "").split(",") if c.strip()]
    return {
        "id": rid,
        "conditions": conditions,
        "conclusion": (request.form.get("conclusion") or "").strip(),
        "certainty": _certainty(request.form.get("certainty"), fallback_certainty),
        "explain": (request.form.get("explain") or "").strip(),
        "recommendation": (request.form.get("recommendation") or "").strip(),
    }


@bp.get("/rules")
@login_required
def rules_list():
    return render_template("rules/list.html", rules=rules_repo.get_all())


@bp.route("/rules/new", methods=["GET", "POST"])
@expert_or_admin_required
def rules_new():
    if request.method == "POST":
        rid = (request.form.get("id") or "").strip()
        item = _form_rule(rid)

        if not rid:
            flash("ត្រូវការ ID", "danger")
            return render_template("rules/form.html", mode="new", rule=item)
        if rules_repo.get(rid):
            flash(f"Rule ID '{rid}' មានរួចហើយ", "danger")
            return render_template("rules/form.html", mode="new", rule=item)

        try:
            validate(rules_repo.get_all() + [item], rules_array_schema)
        except ValidationError as e:
            flash(f"កំហុសផ្ទៀងផ្ទាត់: {e.message}", "danger")
            return render_template("rules/form.html", mode="new", rule=item)

        rules_repo.save(item, g.current_user.id)
        audit.record("CREATE", "rules", rid, None, item)
        flash("បានបង្កើត Rule", "success")
        return redirect(url_for("rules.rules_list"))

    return render_template("rules/form.html", mode="new", rule={"certainty": 0.8})


@bp.route("/rules/<rid>/edit", methods=["GET", "POST"])
@expert_or_admin_required
def rules_edit(rid):
    rule = rules_repo.get(rid)
    if not rule:
        flash("រកមិនឃើញ Rule", "warning")
        return redirect(url_for("rules.rules_list"))

    if request.method == "POST":
        updated = _form_rule(rid, rule.get("certainty", 0.8))
        try:
            validate([updated if r["id"] == rid else r for r in rules_repo.get_all()], rules_array_schema)
        except ValidationError as e:
            flash(f"កំហុសផ្ទៀងផ្ទាត់: {e.message}", "danger")
            return render_template("rules/form.html", mode="edit", rule=updated)

        rules_repo.save(updated, g.current_user.id)
        audit.record("UPDATE", "rules", rid, rule, updated)
        flash("បានធ្វើបច្ចុប្បន្នភាព Rule", "success")
        return redirect(url_for("rules.rules_list"))

    return render_template("rules/form.html", mode="edit", rule=rule)


@bp.post("/rules/<rid>/delete")
@admin_required
def rules_delete(rid):
    old = rules_repo.get(rid)
    rules_repo.delete(rid)
    if old:
        audit.record("DELETE", "rules", rid, old, None)
    flash("បានលុប Rule", "success")
    return redirect(url_for("rules.rules_list"))
