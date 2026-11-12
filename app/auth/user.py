"""The object templates see as `current_user` (same API the old Flask-Login User had)."""


class CurrentUser:
    is_anonymous = False

    def __init__(self, data: dict):
        self.id = data["id"]  # local Mongo user id (string)
        self.clerk_user_id = data.get("clerk_user_id")
        self.username = data.get("username") or ""
        self.email = data.get("email")
        self.role = data.get("role", "user")
        self.is_active = data.get("is_active", True)
        self.image_url = data.get("image_url")
        self.profile_picture = None  # pictures now come from Clerk: use image_url
        self.created_at = data.get("created_at")

    @property
    def is_authenticated(self):
        return True

    def get_id(self):
        return self.id

    def is_admin(self):
        return self.role == "admin"

    def is_expert(self):
        return self.role == "expert"

    def is_regular_user(self):
        return self.role == "user"

    def can_edit(self):
        return self.role in ("admin", "expert")

    def can_delete(self):
        return self.role == "admin"

    def can_manage_users(self):
        return self.role == "admin"

    def can_toggle_facts(self):
        return self.is_active

    def can_view_facts(self):
        return self.is_active


class AnonymousUser:
    is_anonymous = True
    is_authenticated = False
    is_active = False
    id = None
    username = ""
    email = None
    role = None
    image_url = None
    profile_picture = None

    def get_id(self):
        return None

    def is_admin(self): return False
    def is_expert(self): return False
    def is_regular_user(self): return False
    def can_edit(self): return False
    def can_delete(self): return False
    def can_manage_users(self): return False
    def can_toggle_facts(self): return False
    def can_view_facts(self): return False
