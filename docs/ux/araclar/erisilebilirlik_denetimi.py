"""Uygulama ekranlarında otomatik erişilebilirlik denetimi: ekran okuyucunun okuyacağı adı olmayan öğeler.

Neden: Görme engelli kullanıcı uygulamayı ekran okuyucuyla (Android TalkBack, iPhone VoiceOver) kullanır. Ekran
okuyucu her butonun ADINI okur; adı olmayan bir buton yalnızca "buton" diye okunur ve ne işe yaradığı anlaşılmaz.

Ne yapar: ekran_goruntusu_al.py ile AYNI ekranları aynı cihaz ayarlarıyla açar, Flutter'ın erişilebilirlik
katmanındaki (semantics) etkileşimli öğeleri (buton, bağlantı, sekme, onay kutusu, metin kutusu...) toplar ve adı
boş olanları listeler. Sonucu ../4-degerlendirme/erisilebilirlik-denetimi-sonuc.md dosyasına yazar.

Neden dokunma alanı boyutunu ölçmüyor: Flutter, butonun görünen boyutundan büyük bir dokunma alanı tanıyabilir
(MaterialTapTargetSize). Erişilebilirlik katmanındaki dikdörtgen bunu her zaman yansıtmadığı için ölçüm yanıltıcı
olur. Boyut, gerçek telefonda Google'ın "Erişilebilirlik Tarayıcısı" (Accessibility Scanner) uygulamasıyla denetlenir.

Kullanım: ekran_goruntusu_al.py ile aynı (API demo veriyle çalışırken):
    python docs/ux/araclar/erisilebilirlik_denetimi.py
"""
from __future__ import annotations

import argparse
import asyncio
import re
import sys
from datetime import date
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ekran_goruntusu_al import (MASAUSTU, MASAUSTU_EKRAN, MOBIL, TELEFON, erisilebilirligi_ac,  # noqa: E402
                                giris_yap, yerel_canvaskit)

RAPOR = Path(__file__).resolve().parents[1] / "4-degerlendirme" / "erisilebilirlik-denetimi-sonuc.md"

# Sayfadaki etkileşimli öğeleri, adlarını ve boyutlarını toplayan tarayıcı kodu.
TOPLA = """() => {
  const roller = ['button','link','checkbox','radio','tab','switch','slider','menuitem','textbox'];
  const sonuc = [];
  for (const e of document.querySelectorAll('flt-semantics[role], flt-semantics input, flt-semantics textarea')) {
    const rol = (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') ? 'textbox' : e.getAttribute('role');
    if (!roller.includes(rol)) continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;               // görünmeyen öğe
    const ad = (e.getAttribute('aria-label') || e.textContent || e.placeholder || '').trim().replace(/\\s+/g, ' ');
    sonuc.push({rol, ad: ad.slice(0, 60), g: Math.round(r.width), y: Math.round(r.height),
                x: Math.round(r.left), t: Math.round(r.top)});
  }
  return sonuc;
}"""


async def denetle(tarayici, adres, liste, ayar: dict, cihaz: str):
    """Listedeki her ekranı açıp öğeleri toplar; (cihaz, ekran, öğeler) satırları döndürür."""
    satirlar, acik_hesap, baglam, sayfa = [], "-", None, None
    for ad, hesap, yol in liste:
        if hesap != acik_hesap:
            if baglam:
                await baglam.close()
            baglam = await tarayici.new_context(**ayar)
            sayfa = await baglam.new_page()
            await sayfa.route(re.compile(r"https://www\.gstatic\.com/flutter-canvaskit/.*"), yerel_canvaskit)
            if hesap:
                await giris_yap(sayfa, adres, hesap)
            acik_hesap = hesap
        await sayfa.goto(f"{adres}/#{yol}")
        await sayfa.wait_for_timeout(4000)
        await erisilebilirligi_ac(sayfa)
        satirlar.append((cihaz, ad, await sayfa.evaluate(TOPLA)))
    if baglam:
        await baglam.close()
    return satirlar


def rapor_yaz(satirlar) -> int:
    """Adı olmayan öğeleri Markdown tablosuna yazar ve sayısını döndürür."""
    adsiz, toplam = [], 0
    for cihaz, ekran, ogeler in satirlar:
        toplam += len(ogeler)
        adsiz += [(cihaz, ekran, o) for o in ogeler if not o["ad"]]
    s = ["# Erişilebilirlik denetimi sonucu (otomatik üretildi)", "",
         f"Bu dosyayı `araclar/erisilebilirlik_denetimi.py` üretir; elle düzenleme. Tarih: {date.today().isoformat()}.", "",
         f"Taranan ekran: **{len(satirlar)}**, etkileşimli öğe: **{toplam}**, adı olmayan öğe: **{len(adsiz)}**.", "",
         "Adı olmayan öğe ekran okuyucuda yalnızca \"buton\" diye okunur. Çözüm: Flutter'da `IconButton` için "
         "`tooltip:`, metin kutusu için `InputDecoration(labelText: ...)` ya da `Semantics(label: ...)`.", ""]
    if adsiz:
        s += ["| Cihaz | Ekran | Rol | Konum (x, y) | Boyut |", "|---|---|---|---|---|"]
        s += [f"| {c} | `{e}` | {o['rol']} | {o['x']}, {o['t']} | {o['g']}x{o['y']} |" for c, e, o in adsiz]
    else:
        s.append("Bulgu yok.")
    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    RAPOR.write_text("\n".join(s) + "\n", encoding="utf-8")
    return len(adsiz)


async def ana(adres: str, chrome: str | None) -> None:
    async with async_playwright() as p:
        tarayici = await p.chromium.launch(executable_path=chrome)
        satirlar = await denetle(tarayici, adres, MOBIL, TELEFON, "telefon")
        satirlar += await denetle(tarayici, adres, MASAUSTU, MASAUSTU_EKRAN, "masaüstü")
        await tarayici.close()
    print(f"Adı olmayan öğe: {rapor_yaz(satirlar)}. Rapor: {RAPOR}")


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--adres", default="http://127.0.0.1:8000")
    arg.add_argument("--chrome", default=None)
    secim = arg.parse_args()
    asyncio.run(ana(secim.adres, secim.chrome))
