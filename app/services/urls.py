"""Helpers for normalizing URLs entered in application forms."""

import re


# Compile the scheme pattern once so it can be reused for each entered URL.
_URL_SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def normalize_application_url(url: str) -> str:
    """Trim a URL and add https:// if it has no scheme.

    Existing schemes, such as http:// and https://, are left unchanged.
    """
    value = url.strip()
    if value and not _URL_SCHEME.match(value):
        return f"https://{value}"
    return value
