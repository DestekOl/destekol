"""Gives an existing account the ADMIN role.

Usage: python -m tools.make_admin user@example.com
"""
from __future__ import annotations

import sys

from api.config.settings import load_settings
from api.core.database import connect
from db.migrate import migrate


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    settings = load_settings()
    migrate(settings.database_path)
    conn = connect(settings.database_path)
    changed = conn.execute("UPDATE users SET role = 'ADMIN' WHERE email = ?", (sys.argv[1].lower(),)).rowcount
    conn.close()
    print("done" if changed else "no account with this e-mail; register it first")


if __name__ == "__main__":
    main()
