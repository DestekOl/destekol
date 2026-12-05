"""Yalnız yerel erişim kapısı: loopback olmayan istemciyi ve vekil/tünel başlıklı her isteği reddeder.

Genel API'ye yanlışlıkla bir tünel bu panele yönlendirilse bile istek buradan geçemez: Cloudflare ve vekiller
X-Forwarded-For, Forwarded, CF-Connecting-IP, CF-Ray gibi başlıklar ekler; yerel SSH tüneli ise eklemez.
Host başlığı da loopback adı olmalıdır (DNS yeniden bağlama saldırısına karşı). Testlerde gevşetme yoktur:
TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 1)) ile gerçek kurallar sınanır.
"""
from __future__ import annotations

from maintenance.config import is_loopback

# Bu adlardan biri veya "x-forwarded-" ile başlayan herhangi bir başlık varsa istek reddedilir.
FORBIDDEN_HEADERS = frozenset({b"forwarded", b"cf-connecting-ip", b"cf-ray", b"cf-visitor", b"x-real-ip",
                               b"true-client-ip", b"via"})
LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "[::1]"})
REFUSED = b"Forbidden: the maintenance panel is local-only."


def _host_only(value: str) -> str:
    """Host başlığından portu atar ([::1]:8091 -> [::1])."""
    if value.startswith("["):
        return value[: value.find("]") + 1]
    return value.rsplit(":", 1)[0] if ":" in value else value


class LocalOnlyMiddleware:
    """Saf ASGI ara katmanı."""

    def __init__(self, app):
        """Sarılan uygulamayı saklar."""
        self.app = app

    def _allowed(self, scope) -> bool:
        """İstemci loopback mi, başlıklar temiz mi, Host loopback adı mı?"""
        client = scope.get("client")
        host = client[0] if client else None
        if not is_loopback(host):
            return False
        names = []
        for raw_name, raw_value in scope.get("headers", []):
            name = raw_name.lower()
            if name in FORBIDDEN_HEADERS or name.startswith(b"x-forwarded-"):
                return False
            if name == b"host":
                names.append(raw_value.decode("latin-1").lower())
        return len(names) == 1 and _host_only(names[0]) in LOCAL_HOSTS

    async def __call__(self, scope, receive, send):
        """Yalnız izin verilen HTTP isteklerini uygulamaya geçirir."""
        if scope["type"] == "lifespan":
            await self.app(scope, receive, send)
            return
        if scope["type"] != "http" or not self._allowed(scope):
            if scope["type"] == "http":
                await send({"type": "http.response.start", "status": 403,
                            "headers": [(b"content-type", b"text/plain; charset=utf-8"),
                                        (b"content-length", str(len(REFUSED)).encode())]})
                await send({"type": "http.response.body", "body": REFUSED})
            else:
                await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(scope, receive, send)
