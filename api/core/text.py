from __future__ import annotations

_TURKISH = str.maketrans({"İ": "i", "I": "ı"})
# LIKE wildcards typed by the user are literal characters; the SQL side says ESCAPE with the same backslash.
_LIKE_LITERALS = str.maketrans({c: "\\" + c for c in "\\%_"})


def fold(value: str | None) -> str | None:
    """Turkish-aware lower case; SQLite's own lower()/LIKE only understand ASCII letters."""
    return None if value is None else value.translate(_TURKISH).lower()


def like_pattern(value: str) -> str:
    """'contains' pattern for LIKE ? ESCAPE."""
    return f"%{value.translate(_LIKE_LITERALS)}%"


def squeeze(value: str) -> str:
    return " ".join(value.split())


def display_name(user: dict) -> str:
    """Public name: organization name, or first name + surname initial; the full name stays private."""
    if user.get("organization_name"):
        return user["organization_name"]
    return f"{user['first_name']} {user['last_name'][0]}."
