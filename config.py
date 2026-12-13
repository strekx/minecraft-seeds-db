import os
import secrets

secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_urlsafe(32)
session_cookie_secure = (
    os.environ.get("FLASK_SESSION_COOKIE_SECURE", "").lower() == "true"
)
