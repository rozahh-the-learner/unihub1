"""Application configuration."""
from __future__ import annotations

import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "unihub-dev-secret-change-me")
