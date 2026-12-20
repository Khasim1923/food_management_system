"""Isolated tests using an ephemeral in-memory DB; NEVER use this to run the website."""
import os
os.environ["SECRET_KEY"] = "test-only-not-for-production"
os.environ["DATABASE_URL"] = "postgresql://test:test@localhost/test"
os.environ["DEBUG"] = "1"
os.environ["DEMO_MODE"] = "0"
from .settings import *  # noqa: F401,F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
SMS_MODE = "console"
DEMO_MODE = False
