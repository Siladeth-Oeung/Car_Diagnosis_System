"""Central configuration. Everything comes from environment variables / .env."""
import base64
import os

from dotenv import load_dotenv

load_dotenv()


def _frontend_api_from_key(publishable_key: str) -> str:
    """A Clerk publishable key is `pk_<env>_<base64(frontend-api-host + '$')>`."""
    try:
        encoded = publishable_key.split("_", 2)[2]
        encoded += "=" * (-len(encoded) % 4)
        return base64.b64decode(encoded).decode().rstrip("$")
    except Exception:
        return ""


def _csv(name: str, default: str = "") -> list[str]:
    return [p.strip() for p in os.getenv(name, default).split(",") if p.strip()]


class Config:
    DEBUG = os.getenv("FLASK_DEBUG") == "1"
    SECRET_KEY = os.getenv("SECRET_KEY")

    # MongoDB
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "car_troubleshooting")

    # Clerk
    CLERK_PUBLISHABLE_KEY = os.getenv("CLERK_PUBLISHABLE_KEY", "")
    CLERK_SECRET_KEY = os.getenv("CLERK_SECRET_KEY", "")
    CLERK_FRONTEND_API = os.getenv("CLERK_FRONTEND_API") or _frontend_api_from_key(
        os.getenv("CLERK_PUBLISHABLE_KEY", "")
    )
    # Origins allowed in the session token's `azp` claim, e.g. http://localhost:5000
    CLERK_AUTHORIZED_PARTIES = _csv("CLERK_AUTHORIZED_PARTIES", "http://localhost:5000")
    # Optional PEM public key (Clerk dashboard -> API keys) for network-less JWT checks
    CLERK_JWT_KEY = os.getenv("CLERK_JWT_KEY") or None

    # Emails that become `admin` the first time they sign in (verified email only)
    ADMIN_EMAILS = {e.lower() for e in _csv("ADMIN_EMAILS")}
