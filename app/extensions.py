"""Third-party clients, created once per app."""
from flask import Flask, current_app
from pymongo import MongoClient


def init_mongo(app: Flask) -> None:
    client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=5000)
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = client[app.config["MONGO_DB_NAME"]]


def get_clerk():
    """Lazy Clerk backend client (so scripts can run without Clerk keys)."""
    app = current_app
    if "clerk" not in app.extensions:
        from clerk_backend_api import Clerk

        key = app.config["CLERK_SECRET_KEY"]
        if not key:
            raise RuntimeError("CLERK_SECRET_KEY is not set")
        app.extensions["clerk"] = Clerk(bearer_auth=key)
    return app.extensions["clerk"]
