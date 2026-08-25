"""
app/utils/helpers.py
──────────────────────
Shared utility functions.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def utc_now() -> datetime:
    """Return the current UTC datetime (timezone-aware)."""
    return datetime.now(tz=timezone.utc)


def generate_uuid() -> uuid.UUID:
    """Generate a new UUID4."""
    return uuid.uuid4()


def safe_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent path traversal attacks.
    Strips directory components and replaces dangerous characters.
    """
    name = Path(filename).name
    # Replace spaces and dangerous chars
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
    return safe or "upload"


def format_file_size(size_bytes: Optional[int]) -> str:
    """Return a human-readable file size string."""
    if size_bytes is None:
        return "unknown"
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    return f"{size_bytes / (1024 ** 3):.1f} GB"
