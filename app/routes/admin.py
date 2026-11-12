from datetime import datetime

from flask import Blueprint, flash, g, jsonify, redirect, render_template, request, url_for

from app.auth import admin_required
from app.auth.user import CurrentUser
from app.db.repositories import audit_repo, facts_repo, rules_repo, users_repo
from app.extensions import get_clerk
from app.services import audit

bp = Blueprint("admin", __name__)

BACK = "admin.admin_users"


@bp.route("/admin/users")
@admin_required
def admin_users():
    users = [CurrentUser(u) for u in users_repo.list_all()]
    return render_template(
        "admin/users.html",
        users=users,
        audit_logs=audit_repo.list_logs(limit=50),
        facts_count=facts_repo.count(),
        rules_count=rules_repo.count(),
        current_time=datetime.now(),
    )


@bp.route("/admin/users/<user_id>/update_role", methods=["POST"])
@admin_required
def admin_update_user_role(user_id):
    new_role = request.form.get("role")
    target = users_repo.get(user_id)
    if new_role not in users_repo.ROLES:
        flash("តួនាទីមិនត្រឹមត្រូវ", "danger")
    elif not target:
        flash("រកមិនឃើញអ្នកប្រើប្រាស់", "warning")
    elif user_id == g.current_user.id and new_role != "admin":
        flash("មិនអាចដកសិទ្ធិអ្នកគ្រប់គ្រងពីគណនីផ្ទាល់ខ្លួន", "warning")
    elif users_repo.update_role(user_id, new_role):
        audit.record("UPDATE", "users", user_id, {"role": target["role"]}, {"role": new_role})
        flash(f"បានធ្វើបច្ចុប្បន្នភាពតួនាទីអ្នកប្រើប្រាស់ទៅ {new_role}", "success")
    else:
        flash("មិនអាចធ្វើបច្ចុប្បន្នភាពតួនាទីអ្នកប្រើប្រាស់", "danger")
    return redirect(url_for(BACK))


@bp.route("/admin/users/add", methods=["POST"])
@admin_required
def admin_add_user():
    """Pre-register an email with a role. The person then signs up through Clerk."""
    username = request.form.get("username", "").strip()
    email = request.form.get("email", "").strip()
    role = request.form.get("role", "user")
    if not email or "@" not in email or role not in users_repo.ROLES:
        flash("ត្រូវការអ៊ីមែល និងតួនាទីត្រឹមត្រូវ", "danger")
        return redirect(url_for(BACK))
    try:
        uid = users_repo.create_pending(username or email.split("@")[0], email, role)
        audit.record("CREATE", "users", uid, None, {"username": username, "email": email, "role": role})
        flash(f"បានចុះឈ្មោះ '{email}' ជាមុន។ ពួកគេត្រូវចុះឈ្មោះ (Sign up) ដោយប្រើអ៊ីមែលនេះ", "success")
    except Exception as e:
        flash(f"មិនអាចបង្កើតអ្នកប្រើប្រាស់: {e}", "danger")
    return redirect(url_for(BACK))


@bp.route("/admin/users/toggle/<user_id>", methods=["POST"])
@admin_required
def admin_toggle_user_status(user_id):
    if user_id == g.current_user.id:
        flash("មិនអាចប្តូរស្ថានភាពផ្ទាល់ខ្លួន", "warning")
        return redirect(url_for(BACK))
    target = users_repo.get(user_id)
    if not target:
        flash("រកមិនឃើញអ្នកប្រើប្រាស់", "warning")
    else:
        new_status = not target.get("is_active", True)
        users_repo.set_active(user_id, new_status)
        audit.record("UPDATE", "users", user_id, {"is_active": not new_status}, {"is_active": new_status})
        flash("បានធ្វើបច្ចុប្បន្នភាពស្ថានភាពអ្នកប្រើប្រាស់ដោយជោគជ័យ", "success")
    return redirect(url_for(BACK))


@bp.route("/admin/users/edit", methods=["POST"])
@admin_required
def admin_edit_user():
    """Only the display name is editable here; email and password are managed in Clerk."""
    user_id = request.form.get("user_id")
    username = request.form.get("username", "").strip()
    target = users_repo.get(user_id) if user_id else None
    if not target:
        flash("រកមិនឃើញអ្នកប្រើប្រាស់", "warning")
    elif not username:
        flash("ត្រូវការឈ្មោះអ្នកប្រើប្រាស់", "danger")
    else:
        users_repo.update_username(user_id, username)
        audit.record("UPDATE", "users", user_id, {"username": target["username"]}, {"username": username})
        flash(f"បានធ្វើបច្ចុប្បន្នភាពអ្នកប្រើប្រាស់ '{username}' ដោយជោគជ័យ", "success")
    return redirect(url_for(BACK))


@bp.route("/admin/users/delete", methods=["POST"])
@admin_required
def admin_delete_user():
    user_id = request.form.get("user_id")
    if not user_id:
        flash("ត្រូវការ User ID", "danger")
        return redirect(url_for(BACK))
    if user_id == g.current_user.id:
        flash("មិនអាចលុបគណនីផ្ទាល់ខ្លួន", "warning")
        return redirect(url_for(BACK))
    target = users_repo.get(user_id)
    if not target:
        flash("រកមិនឃើញអ្នកប្រើប្រាស់", "warning")
        return redirect(url_for(BACK))

    clerk_failed = False
    if target.get("clerk_user_id"):
        try:
            get_clerk().users.delete(user_id=target["clerk_user_id"])
        except Exception:
            clerk_failed = True
    users_repo.delete(user_id)
    audit.record("DELETE", "users", user_id,
                 {k: target.get(k) for k in ("username", "email", "role", "is_active")}, None)
    flash("បានលុបអ្នកប្រើប្រាស់ដោយជោគជ័យ", "success")
    if clerk_failed:
        flash("លុបពីមូលដ្ឋានទិន្នន័យរួច ប៉ុន្តែមិនអាចលុបពី Clerk — សូមលុបក្នុង Clerk Dashboard", "warning")
    return redirect(url_for(BACK))


# ---------------------------- audit log ----------------------------

def _jsonable(doc):
    out = dict(doc)
    if isinstance(out.get("created_at"), datetime):
        out["created_at"] = out["created_at"].isoformat()
    return out


@bp.route("/admin/audit/delete/<log_id>", methods=["POST"])
@admin_required
def delete_audit_log(log_id):
    return jsonify({"success": True, "deleted": audit_repo.delete_many([log_id])})


@bp.route("/admin/audit/delete-batch", methods=["POST"])
@admin_required
def delete_audit_logs_batch():
    log_ids = (request.get_json(silent=True) or {}).get("log_ids", [])
    if not log_ids:
        return jsonify({"success": False, "error": "មិនមាន log IDs បានផ្តល់"})
    return jsonify({"success": True, "deleted": audit_repo.delete_many(log_ids)})


@bp.route("/admin/audit/export/<log_id>")
@admin_required
def export_audit_log(log_id):
    log = audit_repo.get(log_id)
    if not log:
        flash("រកមិនឃើញកំណត់ហេតុ", "danger")
        return redirect(url_for(BACK))
    response = jsonify(_jsonable(log))
    response.headers["Content-Disposition"] = f"attachment; filename=audit_log_{log_id}.json"
    return response


@bp.route("/admin/audit/export-batch")
@admin_required
def export_audit_logs_batch():
    ids = [i for i in request.args.get("ids", "").split(",") if i]
    if not ids:
        flash("មិនមានកំណត់ហេតុបានជ្រើសរើស", "warning")
        return redirect(url_for(BACK))
    response = jsonify([_jsonable(d) for d in audit_repo.get_many(ids)])
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    response.headers["Content-Disposition"] = f"attachment; filename=audit_logs_{stamp}.json"
    return response


@bp.route("/admin/audit/clear-all", methods=["POST"])
@admin_required
def clear_all_audit_logs():
    return jsonify({"success": True, "deleted": audit_repo.clear()})
