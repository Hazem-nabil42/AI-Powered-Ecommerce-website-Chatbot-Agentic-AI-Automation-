from .base import *  # noqa: F403

from django.core.exceptions import ImproperlyConfigured

DEBUG = False

if not (os.getenv("DB_USER") or os.getenv("POSTGRES_USER")):
	raise ImproperlyConfigured("DB_USER (or POSTGRES_USER) is required in production")
if not (os.getenv("DB_PASSWORD") or os.getenv("POSTGRES_PASSWORD")):
	raise ImproperlyConfigured("DB_PASSWORD (or POSTGRES_PASSWORD) is required in production")
if not ALLOWED_HOSTS:
	raise ImproperlyConfigured("ALLOWED_HOSTS is required in production")
