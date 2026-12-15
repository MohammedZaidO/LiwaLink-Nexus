"""Vercel Python Serverless ASGI entrypoint for LiwaLink Nexus FastAPI backend."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("VERCEL", "1")

_API_DIR = str(Path(__file__).resolve().parent)
if _API_DIR not in sys.path:
    sys.path.insert(0, _API_DIR)

from app.main import app  # noqa: E402, F401
