"""Günlükler: dönen günlük dosyaları, istek başına tek satır ve istemci hata günlüğü.

Katman: çekirdek. Dosyalar (settings.logs_dir):
  server.log         bütün sunucu günlüğü (istek satırları dahil)
  error.log          yalnız WARNING ve üstü (hatalar, reddedilen yüklemeler, kayıp /uploads dosyaları)
  client-errors.log  istemcilerin (web/mobil uygulama) bildirdiği hatalar, satır başına bir JSON
Aynı kayıtlar ayrıca standart çıktıya (systemd: journalctl) yazılır.
Gizlilik: istek satırına yalnız yöntem, yol (sorgu dizesi YOK), durum, süre, boyut, adres, kullanıcı aracısı, yüklemelerde
Content-Length ve içerik türü girer. Authorization, Cookie, parola, kod, dosya içeriği hiçbir zaman yazılmaz.
Adres, uvicorn'un --proxy-headers ile güvenilir proxy'den çözdüğü istemci adresidir (deps.py ile aynı); CF-Connecting-IP
ve sahte olabilecek X-Forwarded-For burada ayrıca okunmaz.
"""
from __future__ import annotations

import json
import logging
import re
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
BACKUPS = 5
# Kullanıcı aracısı ve içerik türü gibi istemcinin yazdığı değerlerin günlükteki üst uzunluğu.
MAX_VALUE = 160
# Hata cevabının günlüğe alınan ilk baytı (yükleme hataları: "Dosya çok büyük" gibi, JSON mesajı).
MAX_DETAIL = 300
_OWNED = "_destekol_handler"
_UNSAFE = re.compile(r"[^\x20-\x7e -￿]")
_FORMAT = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

access = logging.getLogger("destekol.access")
client = logging.getLogger("destekol.client")


def clean(value: str, limit: int = MAX_VALUE) -> str:
    """İstemcinin yazdığı metni tek satıra indirir ve keser: satır sonları ve kontrol karakterleri '?' olur (günlük sahteciliği)."""
    return _UNSAFE.sub("?", value)[:limit]


def _attach(logger: logging.Logger, handler: logging.Handler) -> None:
    """Önceki kurulumun bıraktığı bizim işleyicilerimizi kapatıp çıkarır ve yenisini ekler (testlerde create_app tekrar çağrılır)."""
    setattr(handler, _OWNED, True)
    logger.addHandler(handler)


def _detach(logger: logging.Logger) -> None:
    """Bu modülün eklediği işleyicileri kapatıp kaldırır."""
    for handler in list(logger.handlers):
        if getattr(handler, _OWNED, False):
            logger.removeHandler(handler)
            handler.close()


def _rotating(path: Path, level: int, formatter: logging.Formatter) -> RotatingFileHandler:
    """Boyutu dolunca dönen (server.log.1 ...) UTF-8 dosya işleyicisi."""
    handler = RotatingFileHandler(path, maxBytes=MAX_BYTES, backupCount=BACKUPS, encoding="utf-8", delay=True)
    handler.setLevel(level)
    handler.setFormatter(formatter)
    return handler


def setup_logging(log_dir: Path) -> None:
    """Günlük klasörünü ve işleyicileri kurar. Klasör açılamazsa yalnız standart çıktıya yazılır (uygulama yine açılır)."""
    root = logging.getLogger("destekol")
    _detach(root)
    _detach(client)
    root.setLevel(logging.INFO)
    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(_FORMAT)
    _attach(root, stream)
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        _attach(root, _rotating(log_dir / "server.log", logging.INFO, _FORMAT))
        _attach(root, _rotating(log_dir / "error.log", logging.WARNING, _FORMAT))
        # İstemci günlüğü kendi dosyasındadır, sunucu günlüğüne karışmaz.
        client.propagate = False
        client.setLevel(logging.INFO)
        _attach(client, _rotating(log_dir / "client-errors.log", logging.INFO, logging.Formatter("%(message)s")))
    except OSError:
        root.exception("log directory %s is not writable, logging to stdout only", log_dir)
        client.propagate = True


def log_client_error(record: dict) -> None:
    """İstemci hata raporunu client-errors.log'a tek JSON satırı olarak yazar (json.dumps satır sonlarını kaçışlar)."""
    client.info(json.dumps(record, ensure_ascii=False))


def _is_upload(path: str, content_type: str) -> bool:
    """Yükleme (multipart) isteği veya /uploads altındaki bir dosya isteği mi?"""
    return content_type.startswith("multipart/") or path.startswith("/uploads")


class RequestLogMiddleware:
    """İstek başına tek günlük satırı yazan saf ASGI ara katmanı (gövdeyi tamponlamaz, akışı bozmaz)."""

    def __init__(self, app) -> None:
        """Sarılan uygulamayı saklar."""
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        """İsteği geçirir; durum, süre, boyut ve (hata varsa) ayrıntıyı toplayıp bir satır yazar."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        path = clean(scope["path"], 300)
        content_type = headers.get("content-type", "")
        upload = _is_upload(path, content_type)
        seen = {"status": 500, "bytes": 0, "detail": b""}

        async def spy(message) -> None:
            """Cevabın durumunu ve boyutunu sayar; yükleme hatalarında gövdenin başını alır."""
            if message["type"] == "http.response.start":
                seen["status"] = message["status"]
            elif message["type"] == "http.response.body":
                body = message.get("body", b"")
                seen["bytes"] += len(body)
                if upload and seen["status"] >= 400 and len(seen["detail"]) < MAX_DETAIL:
                    seen["detail"] += body[:MAX_DETAIL]
            await send(message)

        try:
            await self.app(scope, receive, spy)
        except Exception:
            self._write(scope, headers, path, content_type, upload, seen, started, failed=True)
            raise
        self._write(scope, headers, path, content_type, upload, seen, started, failed=False)

    @staticmethod
    def _write(scope, headers, path, content_type, upload, seen, started, failed: bool) -> None:
        """Satırı yazar. 5xx ve yakalanmayan hata ERROR, yükleme ve /uploads'taki 4xx WARNING, gerisi INFO."""
        status = seen["status"]
        client_addr = scope.get("client")
        parts = [f"method={scope['method']}", f"path={path}", f"status={status}",
                 f"ms={(time.perf_counter() - started) * 1000:.0f}", f"bytes={seen['bytes']}",
                 f"ip={client_addr[0] if client_addr else '-'}", f'ua="{clean(headers.get("user-agent", "-"))}"']
        if upload and "content-length" in headers:
            parts.append(f"clen={clean(headers['content-length'], 20)}")
        if upload and content_type:
            parts.append(f'ctype="{clean(content_type)}"')
        if seen["detail"]:
            parts.append(f'detail="{clean(seen["detail"].decode("utf-8", "replace"), MAX_DETAIL)}"')
        level = logging.INFO
        if failed or status >= 500:
            level = logging.ERROR
        elif status >= 400 and upload:
            level = logging.WARNING
        access.log(level, " ".join(parts), exc_info=failed)


class BodyLimitMiddleware:
    """Belirli bir yola gelen isteği Content-Length'e bakarak (gövdeyi okumadan) 413 ile geri çevirir."""

    def __init__(self, app, path: str, max_bytes: int) -> None:
        """Sarılan uygulamayı, sınırlanacak tam yolu ve bayt üst sınırını saklar."""
        self.app, self.path, self.max_bytes = app, path, max_bytes

    async def __call__(self, scope, receive, send) -> None:
        """Yol eşleşiyor ve bildirilen uzunluk sınırı aşıyorsa JSON 413 döndürür."""
        if scope["type"] == "http" and scope["path"] == self.path:
            for key, value in scope["headers"]:
                if key == b"content-length" and value.isdigit() and int(value) > self.max_bytes:
                    body = b'{"detail":"Request too large.","code":"report.too_large"}'
                    await send({"type": "http.response.start", "status": 413,
                                "headers": [(b"content-type", b"application/json"),
                                            (b"content-length", str(len(body)).encode())]})
                    await send({"type": "http.response.body", "body": body})
                    return
        await self.app(scope, receive, send)
