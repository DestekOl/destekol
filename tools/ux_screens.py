"""Uygulamanın ana ekranlarının görüntüsünü alır (docs/ux/EKRANLAR.md için).

Derlenmiş web uygulamasını (web_dist, API ile aynı adresten sunulur) başsız Chrome'da açar, demo hesaplarla giriş
yapar ve listedeki sayfaları telefon (390x844, Android kimliğiyle) ve masaüstü (1366x860) boyutunda kaydeder. Elle
alınan görüntüler her arayüz değişikliğinde eskir; bu araç aynı ekranları aynı boyutta tek komutla yeniden üretir.

Flutter ekranı tuvale çizdiği için sayfadaki öğeler uygulamanın erişilebilirlik (semantics) katmanı açılarak bulunur.
Bu katmanı ekran okuyucular da kullanır. CanvasKit internetten indirilemezse web_dist/canvaskit kopyası kullanılır.

Kullanım (API demo veriyle çalışırken):
    python -m tools.seed_demo
    uvicorn api.main:create_app --factory
    pip install playwright && python -m playwright install chromium
    python -m tools.ux_screens [--url http://127.0.0.1:8000] [--chrome yol]
Playwright requirements-dev.txt içinde değildir; yalnız bu araç ve tools.ux_a11y kullanır.
"""
from __future__ import annotations

import argparse
import asyncio
import re
from pathlib import Path

from playwright.async_api import Browser, Page, Route, async_playwright

ROOT = Path(__file__).resolve().parents[1]
CANVASKIT = ROOT / "web_dist" / "canvaskit"
OUTPUT = ROOT / "docs" / "ux" / "ekranlar"
PASSWORD = "Demo12345"                                  # tools/seed_demo.py içindeki demo parola
CANVASKIT_URL = re.compile(r"https://www\.gstatic\.com/flutter-canvaskit/.*")

# (dosya adı, giriş yapılacak demo hesap ya da None, sayfa). Sıra, kullanıcı yolculuğunun sırasıdır.
PHONE_SCREENS = [
    ("01-kesfet-misafir", None, "/"),
    ("02-giris", None, "/login"),
    ("03-kesfet", "ayse", "/"),
    ("04-ilan-detay-baskasinin", "ayse", "/listing/4"),
    ("05-ilan-detay-kendi", "ayse", "/listing/1"),
    ("06-ilan-ver", "ayse", "/new"),
    ("07-ilanlarim", "ayse", "/mine"),
    ("08-talepler", "ayse", "/requests"),
    ("09-talep-veren", "ayse", "/requests/1"),
    ("10-talep-alan-teslim-kodu", "mehmet", "/requests/1"),
    ("11-bildirimler", "ayse", "/inbox"),
    ("12-profil", "ayse", "/profile"),
    ("13-dogrulama", "mehmet", "/verify"),
]
DESKTOP_SCREENS = [
    ("01-kesfet", "ayse", "/"),
    ("02-talep-iki-panel", "ayse", "/requests/1"),
    ("03-yonetim", "admin", "/admin"),
]

# Telefon görüntüsü gerçek bir Android telefon gibi açılır. Flutter platformu tarayıcının kimliğinden anlar; masaüstü
# Chrome'da "masaüstü yoğunluğu" seçip butonları 8 piksel küçültür, telefonda küçültmez.
PHONE = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True,
         "user_agent": "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/131.0.0.0 Mobile Safari/537.36"}
DESKTOP = {"viewport": {"width": 1366, "height": 860}}


async def local_canvaskit(route: Route) -> None:
    """CanvasKit isteğini web_dist/canvaskit içindeki aynı dosyaya yönlendirir; dosya yoksa isteği keser."""
    match = re.search(r"flutter-canvaskit/[^/]+/(.*)$", route.request.url)
    file = CANVASKIT / match.group(1) if match else None
    if file and file.exists():
        kind = "application/wasm" if file.suffix == ".wasm" else "text/javascript"
        await route.fulfill(path=str(file), content_type=kind)
    else:
        await route.abort()


async def enable_semantics(page: Page) -> None:
    """Flutter'ın gizli "erişilebilirliği aç" düğmesine basar; ekrandaki öğeler HTML olarak görünür olur.

    Masaüstünde kodla tıklamak yeter. Telefon kimliğinde Flutter yalnız gerçek dokunmaya güvenir; öğe oluşmadıysa
    Playwright'ın gerçek fare tıklamasıyla bir kez daha denenir.
    """
    placeholder = page.locator("flt-semantics-placeholder")
    if await placeholder.count() == 0:
        return                                          # zaten açık
    await page.evaluate("() => document.querySelector('flt-semantics-placeholder')?.click()")
    await page.wait_for_timeout(700)
    if await page.locator("flt-semantics").count() == 0 and await placeholder.count():
        await placeholder.first.click(force=True)
        await page.wait_for_timeout(1000)


async def sign_in(page: Page, url: str, account: str) -> None:
    """Giriş sayfasında demo hesapla oturum açar. Oturum tarayıcıda saklandığı için sonraki sayfalar açık gelir."""
    await page.goto(f"{url}/#/login")
    await page.wait_for_timeout(5000)
    await enable_semantics(page)
    for label, value in (("E-posta", f"{account}@demo.destekol.com.tr"), ("Parola", PASSWORD)):
        field = page.locator(f"input[aria-label='{label}']").first
        await field.click()
        await field.fill(value)
    await page.get_by_role("button", name=re.compile("^Giriş yap$")).click()
    await page.wait_for_timeout(3500)


async def visit(browser: Browser, url: str, screens, device: dict):
    """Ekranları sırayla açar; her biri için (ad, açık sayfa) verir. Hesap değişince temiz oturum açar."""
    account, context = "-", None
    page: Page | None = None
    try:
        for name, who, path in screens:
            if who != account:
                if context:
                    await context.close()
                context = await browser.new_context(**device)
                page = await context.new_page()
                await page.route(CANVASKIT_URL, local_canvaskit)
                if who:
                    await sign_in(page, url, who)
                account = who
            await page.goto(f"{url}/#{path}")
            await page.wait_for_timeout(4500)          # veri yüklensin, animasyonlar bitsin
            await page.mouse.move(1, 1)                 # fare bir butonun üstünde kalıp renk değiştirmesin
            await page.wait_for_timeout(300)
            yield name, page
    finally:
        if context:
            await context.close()


async def capture(url: str, chrome: str | None) -> None:
    """Bütün ekranları kaydeder: docs/ux/ekranlar/mobil ve docs/ux/ekranlar/masaustu."""
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(executable_path=chrome)
        for screens, device, folder in ((PHONE_SCREENS, PHONE, "mobil"), (DESKTOP_SCREENS, DESKTOP, "masaustu")):
            (OUTPUT / folder).mkdir(parents=True, exist_ok=True)
            async for name, page in visit(browser, url, screens, device):
                target = OUTPUT / folder / f"{name}.png"
                await page.screenshot(path=target)
                print("kaydedildi:", target.relative_to(ROOT))
        await browser.close()


def arguments() -> argparse.Namespace:
    """Komut satırı: API adresi ve isteğe bağlı Chrome yolu."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="API ve web uygulamasının adresi")
    parser.add_argument("--chrome", default=None, help="İsteğe bağlı: kullanılacak Chrome dosyasının yolu")
    return parser.parse_args()


if __name__ == "__main__":
    args = arguments()
    asyncio.run(capture(args.url, args.chrome))
