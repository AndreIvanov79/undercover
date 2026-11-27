"""The connection to the UnderCover backend."""

import os

import httpx


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
    return httpx.Client(base_url=url, timeout=30)
