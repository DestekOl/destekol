"""Var olan bir hesaba ADMIN (yönetici) rolü verir.

Yönetici rolünü API vermez (güvenlik gereği: yetki yükseltme yolu açık olmasın). İlk yönetici bu betikle atanır.
Önce kişi normal kayıt olmalıdır. Betik kendisi hata mesajı olarak bu açıklamayı gösterir.

Kullanım: python -m tools.make_admin kisi@ornek.com
"""
from __future__ import annotations

import sys

from api.config.settings import load_settings
from api.core.database import connect
from db.migrate import migrate


def main() -> None:
    """E-postası verilen hesabı yönetici yapar ve sonucu yazdırır."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    settings = load_settings()
    migrate(settings.database_path)
    conn = connect(settings.database_path)
    # E-posta veritabanında hep küçük harf saklandığı için küçültülerek aranır.
    changed = conn.execute("UPDATE users SET role = 'ADMIN' WHERE email = ?", (sys.argv[1].lower(),)).rowcount
    conn.close()
    print("done" if changed else "no account with this e-mail; register it first")


if __name__ == "__main__":
    main()
