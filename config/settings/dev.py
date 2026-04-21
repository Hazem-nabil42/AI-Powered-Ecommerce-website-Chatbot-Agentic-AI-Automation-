import os

os.environ.setdefault("SECRET_KEY", "dev-only-secret-key")
os.environ.setdefault("ALLOWED_HOSTS", "localhost,127.0.0.1")

from .base import *  # noqa: F403

DEBUG = True

# Dev profile defaults to PostgreSQL; values can be overridden in .env.
os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
