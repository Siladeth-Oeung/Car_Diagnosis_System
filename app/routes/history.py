from flask import Blueprint, flash, g, redirect, render_template, url_for

from app.auth import login_required
from app.db.repositories import history_repo

bp = Blueprint("history", __name__)


def _decorate(item: dict) -> dict:
    item = dict(item)
    ts = item.get("timestamp")
    item["formatted_timestamp"] = ts.replace("T", " ") if ts else "មិនស្គាល់ពេលវេលា"

    results = sorted(item.get("results") or [], key=lambda r: r.get("confidence", 0), reverse=True)
    if results:
        top = results[0]
        item["top_conclusion"] = top.get("conclusion", "មិនស្គាល់")
        item["top_confidence"] = int(max(0.0, min(1.0, float(top.get("confidence", 0)))) * 100)
    else:
        item["top_conclusion"] = "គ្មានលទ្ធផលវិនិច្ឆ័យ"
        item["top_confidence"] = 0
    return item


@bp.route("/history")
@login_required
def history_list():
    try:
        items = [_decorate(i) for i in history_repo.get_all(g.current_user.id)]
        return render_template("history/list.html", items=items)
    except Exception:
        flash("កំហុសក្នុងការទាញយកប្រវត្តិ", "danger")
        return render_template("history/list.html", items=[])


@bp.route("/history/<hid>")
@login_required
def history_detail(hid):
    item = history_repo.get(hid, g.current_user.id)
    if not item:
        flash("រកមិនឃើញធាតុប្រវត្តិ", "warning")
        return redirect(url_for("history.history_list"))
    return render_template("history/detail.html", item=item)


@bp.route("/history/delete/<hid>", methods=["POST"])
@login_required
def delete_history(hid):
    # Only the owner may delete (the old code let any signed-in user delete any entry).
    old = history_repo.get(hid, g.current_user.id)
    if old and history_repo.delete(hid, g.current_user.id):
        from app.services import audit

        audit.record("DELETE", "history", hid, old, None)
        flash("បានលុបធាតុប្រវត្តិ", "success")
    else:
        flash("រកមិនឃើញធាតុប្រវត្តិ", "warning")
    return redirect(url_for("history.history_list"))
