"""WSGI entrypoint, e.g. ``gunicorn wsgi:app``."""
import sys

from app import create_app
from app.helper.config import Config
from app.helper.config_base import ConfigError

try:
    app = create_app(Config)
except ConfigError as exc:
    # One clear line before the traceback, for people reading `docker logs`.
    print(f"Configuration error - the provider can't start: {exc}", file=sys.stderr, flush=True)
    raise
