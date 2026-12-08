"""Redirect targets that come from a request (a ``next`` argument, the referrer)."""

from urllib.parse import urlsplit

from flask import request


def local_redirect_target(target):
    """Return ``target`` as a path on this site, or None when it leads elsewhere.

    A path such as ``/dashboard?page=2`` is kept. A full URL is kept only when it names
    this host, and is cut down to its path and query string. Anything else gives None,
    so the caller falls back to its own default page.
    """
    if not target:
        return None
    parts = urlsplit(target.replace("\\", "/"))
    if parts.scheme or parts.netloc:
        if parts.scheme not in ("http", "https") or parts.netloc.lower() != request.host.lower():
            return None
    path = parts.path or "/"
    if not path.startswith("/") or path.startswith("//"):
        return None
    return path + ("?" + parts.query if parts.query else "")
