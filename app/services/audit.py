"""One-liner audit helper for routes: records who did what, from where."""
from flask import g, request

from app.db.repositories import audit_repo


def record(action, table_name, record_id, old=None, new=None):
    user = g.current_user
    return audit_repo.log(
        user_id=user.id if user.is_authenticated else None,
        username=user.username if user.is_authenticated else None,
        action=action,
        table_name=table_name,
        record_id=record_id,
        old_value=old,
        new_value=new,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
    )
