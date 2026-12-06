"""Uygulamanın ekran görüntülerini otomatik alır (UX belgeleri için).

Neden: Ekran envanteri ve sezgisel değerlendirme gerçek ekranlara dayanmalı. Elle alınan görüntüler her tasarım
değişikliğinde eskir; bu betik aynı ekranları aynı boyutta tek komutla yeniden üretir.

Ne yapar: Derlenmiş web uygulamasını (web_dist, API ile aynı adresten sunulur) başsız Chrome'da açar, demo
hesaplarla giriş yapar, listedeki sayfaları gezip telefon (390x844, Android telefon kimliğiyle) ve masaüstü
(1366x860) boyutunda kaydeder.
Flutter ekranı tuvale çizdiği için sayfadaki öğeler, uygulamanın erişilebilirlik (semantics) katmanı açılarak
bulunur. Bu katmanı ekran okuyucular da kullanır: betiğin bir butonu bulamaması, ekran okuyucunun da
bulamayacağı anlamına gelir.

Kullanım (kök klasörde, API demo veriyle çalışırken):
    python -m tools.seed_demo
    uvicorn api.main:create_app --factory
    pip install playwright && python -m playwright install chromium
    python docs/ux/araclar/ekran_goruntusu_al.py              # varsayılan adres http://127.0.0.1:8000

İnternet yoksa: Flutter çizim motorunu (CanvasKit) normalde Google'ın sunucusundan indirir. Betik bu isteği
web_dist/canvaskit klasöründeki yerel kopyaya yönlendirir, böylece çevrimdışı da çalışır.
"""
from __future__ import annotations

import argparse
import asyncio
import re
from pathlib import Path

from playwright.async_api import Page, Route, async_playwright

KOK = Path(__file__).resolve().parents[3]          # deponun kökü (docs/ux/araclar -> üç üst)
CANVASKIT = KOK / "web_dist" / "canvaskit"
CIKTI = Path(__file__).resolve().parents[1] / "3-ekranlar"
PAROLA = "Demo12345"                                # tools/seed_demo.py içindeki demo parola

# (dosya adı, giriş yapacak hesap ya da None, adres). Sıra, kullanıcı yolculuğunun sırasıdır.
MOBIL = [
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
MASAUSTU = [
    ("01-kesfet", "ayse", "/"),
    ("02-talep-iki-panel", "ayse", "/requests/1"),
    ("03-yonetim", "admin", "/admin"),
]

# Telefon görüntüsü gerçek bir Android telefon gibi açılır. Neden önemli: Flutter platformu tarayıcının kimliğinden
# anlar. Masaüstü Chrome'da "masaüstü yoğunluğu" seçer ve butonları 8 piksel küçültür; telefonda öyle değildir.
TELEFON = {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True,
           "user_agent": "Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/131.0.0.0 Mobile Safari/537.36"}
MASAUSTU_EKRAN = {"viewport": {"width": 1366, "height": 860}}


async def yerel_canvaskit(route: Route) -> None:
    """CanvasKit isteğini web_dist/canvaskit içindeki aynı dosyaya yönlendirir; dosya yoksa isteği keser."""
    eslesme = re.search(r"flutter-canvaskit/[^/]+/(.*)$", route.request.url)
    dosya = CANVASKIT / eslesme.group(1) if eslesme else None
    if dosya and dosya.exists():
        tur = "application/wasm" if dosya.suffix == ".wasm" else "text/javascript"
        await route.fulfill(path=str(dosya), content_type=tur)
    else:
        await route.abort()


async def erisilebilirligi_ac(sayfa: Page) -> None:
    """Flutter'ın gizli "erişilebilirliği aç" düğmesine basar; ekrandaki öğeler HTML olarak görünür olur.

    Masaüstünde kodla tıklamak yeter. Telefon kimliğinde Flutter yalnız gerçek dokunmaya güvenir; bu yüzden
    öğe oluşmadıysa Playwright'ın gerçek fare tıklamasıyla bir kez daha denenir.
    """
    yer_tutucu = sayfa.locator("flt-semantics-placeholder")
    if await yer_tutucu.count() == 0:
        return                                        # zaten açık
    await sayfa.evaluate("() => document.querySelector('flt-semantics-placeholder')?.click()")
    await sayfa.wait_for_timeout(700)
    if await sayfa.locator("flt-semantics").count() == 0 and await yer_tutucu.count():
        await yer_tutucu.first.click(force=True)
        await sayfa.wait_for_timeout(1000)


async def giris_yap(sayfa: Page, adres: str, hesap: str) -> None:
    """Giriş sayfasında demo hesabıyla oturum açar. Oturum tarayıcıda saklandığı için sonraki sayfalar açık gelir."""
    await sayfa.goto(f"{adres}/#/login")
    await sayfa.wait_for_timeout(5000)
    await erisilebilirligi_ac(sayfa)
    for etiket, deger in (("E-posta", f"{hesap}@demo.destekol.com.tr"), ("Parola", PAROLA)):
        alan = sayfa.locator(f"input[aria-label='{etiket}']").first
        await alan.click()
        await alan.fill(deger)
    await sayfa.get_by_role("button", name=re.compile("^Giriş yap$")).click()
    await sayfa.wait_for_timeout(3500)


async def cek(tarayici, adres: str, liste, cihaz: dict, klasor: Path) -> None:
    """Listedeki her sayfayı açar ve kaydeder. Aynı hesap art arda geliyorsa yeniden giriş yapmaz."""
    klasor.mkdir(parents=True, exist_ok=True)
    acik_hesap, baglam, sayfa = "-", None, None
    for ad, hesap, yol in liste:
        if hesap != acik_hesap:                       # hesap değiştiyse temiz bir tarayıcı oturumu aç
            if baglam:
                await baglam.close()
            baglam = await tarayici.new_context(**cihaz)
            sayfa = await baglam.new_page()
            await sayfa.route(re.compile(r"https://www\.gstatic\.com/flutter-canvaskit/.*"), yerel_canvaskit)
            if hesap:
                await giris_yap(sayfa, adres, hesap)
            acik_hesap = hesap
        await sayfa.goto(f"{adres}/#{yol}")
        await sayfa.wait_for_timeout(4500)            # veri yüklensin, animasyonlar bitsin
        await sayfa.mouse.move(1, 1)                  # fare bir butonun üstünde kalıp "üzerine gelme" rengi vermesin
        await sayfa.wait_for_timeout(300)
        await sayfa.screenshot(path=klasor / f"{ad}.png")
        print("kaydedildi:", (klasor / f"{ad}.png").relative_to(KOK))
    if baglam:
        await baglam.close()


async def ana(adres: str, chrome: str | None) -> None:
    async with async_playwright() as p:
        tarayici = await p.chromium.launch(executable_path=chrome)
        await cek(tarayici, adres, MOBIL, TELEFON, CIKTI / "mobil")
        await cek(tarayici, adres, MASAUSTU, MASAUSTU_EKRAN, CIKTI / "masaustu")
        await tarayici.close()


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--adres", default="http://127.0.0.1:8000", help="API ve web uygulamasının adresi")
    arg.add_argument("--chrome", default=None, help="İsteğe bağlı: kullanılacak Chrome dosyasının yolu")
    secim = arg.parse_args()
    asyncio.run(ana(secim.adres, secim.chrome))
