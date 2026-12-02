"""Vercel Python serverless entrypoint for CareerPath AI FastAPI backend."""

import sys
from pathlib import Path

# Ensure `backend/` is on sys.path so `app.*` imports resolve cleanly on Vercel.
_BACKEND_ROOT = str(Path(__file__).resolve().parent.parent)
if _BACKEND_ROOT not in sys.path:
    sys.path.insert(0, _BACKEND_ROOT)

from app.main import app  # noqa: E402

__all__ = ["app"]
