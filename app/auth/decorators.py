from functools import wraps

from flask import abort, flash, g, redirect, request, url_for


def _guard(check, message):
    """Build a decorator: must be signed in + active, and pass `check(user)`."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = g.current_user
            if not user.is_authenticated:
                flash("សូមចូលគណនីដើម្បីចូលទៅកាន់ទំព័រនេះ", "warning")
                target = request.full_path.rstrip("?")
                return redirect(url_for("auth.sign_in", next=target))
            if not user.is_active:
                abort(403, description="គណនីរបស់អ្នកត្រូវបានផ្អាក")
            if check and not check(user):
                flash(message, "danger")
                return redirect(url_for("main.home"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


login_required = _guard(None, "")
admin_required = _guard(lambda u: u.is_admin(), "បដិសេធ។ ត្រូវការសិទ្ធិជាអ្នកគ្រប់គ្រង")
expert_or_admin_required = _guard(
    lambda u: u.can_edit(), "បដិសេធ។ ត្រូវការសិទ្ធិជាអ្នកជំនាញ ឬអ្នកគ្រប់គ្រង"
)
can_edit_required = _guard(lambda u: u.can_edit(), "អ្នកមិនមានសិទ្ធិកែសម្រួលមាតិកា")
can_delete_required = _guard(lambda u: u.can_delete(), "អ្នកមិនមានសិទ្ធិលុបមាតិកា")
