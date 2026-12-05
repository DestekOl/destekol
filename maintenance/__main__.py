"""python -m maintenance [run | set-password]: paneli 127.0.0.1'de başlatır veya panel parolasını ayarlar."""
from __future__ import annotations

import getpass
import sys

import uvicorn

from maintenance.auth import PasswordStore
from maintenance.config import PanelConfigError, load_panel_config
from tools import updater


def set_password() -> int:
    """Parolayı ister (iki kez) ve özetini dosyaya yazar. Parola komut satırı argümanı olarak ALINMAZ (kabuk geçmişine girmesin)."""
    panel = load_panel_config()
    cfg = updater.load_config()
    first = getpass.getpass("Yeni panel parolası: ")
    if first != getpass.getpass("Parolayı tekrar yazın: "):
        print("Parolalar uyuşmuyor.", file=sys.stderr)
        return 1
    store = PasswordStore.beside(cfg.state_dir, panel.min_password_length)
    try:
        store.set(first)
    except PanelConfigError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Parola kaydedildi: {store.path}")
    return 0


def run() -> int:
    """Paneli başlatır. Adres loopback değilse load_panel_config hata verir ve açılmaz."""
    from maintenance.app import create_app
    panel = load_panel_config()
    # proxy_headers=False: istemci adresi hep gerçek TCP eşi olmalı, X-Forwarded-For ile değiştirilemesin.
    uvicorn.run(create_app(panel=panel), host=panel.host, port=panel.port, proxy_headers=False, server_header=False,
                log_level="info")
    return 0


def main(argv: list[str]) -> int:
    """Komut seçimi (varsayılan: run)."""
    command = argv[1] if len(argv) > 1 else "run"
    try:
        if command == "set-password":
            return set_password()
        if command == "run":
            return run()
    except PanelConfigError as exc:
        print(exc, file=sys.stderr)
        return 1
    print("Kullanım: python -m maintenance [run | set-password]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
