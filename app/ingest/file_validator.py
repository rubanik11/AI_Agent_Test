"""Utilities for validating and hashing uploaded files."""
from __future__ import annotations

import hashlib
import os
from typing import Iterable

import filetype

from app.utils.errors import FileTooLargeError, UnsupportedFileTypeError


def detect_mime(path: str) -> str:
    kind = filetype.guess(path)
    if kind:
        return kind.mime
    _, ext = os.path.splitext(path)
    ext = ext.lower()
    mapping = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".txt": "text/plain",
        ".csv": "text/csv",
        ".html": "text/html",
        ".htm": "text/html",
    }
    return mapping.get(ext, "application/octet-stream")


def validate_file(path: str, allowed_mime: Iterable[str], max_size_mb: int) -> str:
    mime = detect_mime(path)
    if mime not in allowed_mime:
        raise UnsupportedFileTypeError(mime)

    size_mb = os.path.getsize(path) / (1024 * 1024)
    if size_mb > max_size_mb:
        raise FileTooLargeError(max_size_mb)

    return mime


def hash_file(path: str) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()
