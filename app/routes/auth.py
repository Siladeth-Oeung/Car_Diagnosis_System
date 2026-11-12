from flask import Blueprint, g, redirect, render_template, request

from app.auth import login_required, safe_next
from app.db.repositories import facts_repo, history_repo, rules_repo

bp = Blueprint("auth", __name__)


def _render(mode, error=False):
    return render_template(
        "auth/sign_in.html", mode=mode, error=error, next=safe_next(request.args.get("next"))
    )


@bp.route("/login")
@bp.route("/sign-in")
def sign_in():
    if g.current_user.is_authenticated:
        return redirect(safe_next(request.args.get("next")))
    return _render("sign_in")


@bp.route("/register")
@bp.route("/sign-up")
def sign_up():
    if g.current_user.is_authenticated:
        return redirect(safe_next(request.args.get("next")))
    return _render("sign_up")


@bp.route("/auth/continue")
def continue_():
    """Landing page after Clerk signs someone in: proves the server accepts the session."""
    if g.current_user.is_authenticated:
        return redirect(safe_next(request.args.get("next")))
    return _render("sign_in", error=True)


@bp.route("/logout")
def sign_out():
    return render_template("auth/sign_out.html")


@bp.route("/profile")
@login_required
def profile():
    user = g.current_user
    return render_template(
        "auth/profile.html",
        user=user,
        user_facts_count=facts_repo.count(user.id),
        user_rules_count=rules_repo.count(user.id),
        user_history_count=history_repo.count(user.id),
    )
