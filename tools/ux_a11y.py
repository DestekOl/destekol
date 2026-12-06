"""Ekran okuyucunun okuyacağı adı olmayan butonları ve alanları bulur (docs/ux/ERISILEBILIRLIK_DENETIMI.md).

Görme engelli kullanıcı uygulamayı ekran okuyucuyla (Android TalkBack, iPhone VoiceOver) kullanır. Ekran okuyucu her
butonun ADINI okur; adı olmayan buton yalnızca "buton" diye okunur ve ne işe yaradığı anlaşılmaz. Bu araç
tools.ux_screens ile aynı ekranları aynı cihaz ayarlarıyla açar, Flutter'ın erişilebilirlik katmanındaki etkileşimli
öğeleri (buton, bağlantı, sekme, onay kutusu, metin kutusu...) toplar ve adı boş olanları listeler.

Dokunma alanı boyutunu ölçmez: Flutter, butonun görünen boyutundan büyük bir dokunma alanı tanıyabilir
(MaterialTapTargetSize) ve erişilebilirlik katmanındaki dikdörtgen bunu her zaman yansıtmaz; ölçüm yanıltıcı olur.
Boyut gerçek telefonda Google'ın Erişilebilirlik Tarayıcısı (Accessibility Scanner) uygulamasıyla denetlenir.

Kullanım: tools.ux_screens ile aynı ön koşullar, sonra  python -m tools.ux_a11y [--url ...] [--chrome yol]
"""
from __future__ import annotations

import asyncio
from datetime import date

from playwright.async_api import async_playwright

from tools.ux_screens import DESKTOP, DESKTOP_SCREENS, PHONE, PHONE_SCREENS, ROOT, arguments, enable_semantics, visit

OUTPUT = ROOT / "docs" / "ux" / "ERISILEBILIRLIK_DENETIMI.md"

# Sayfadaki etkileşimli öğeleri, adlarını, konum ve boyutlarını toplayan tarayıcı kodu.
COLLECT = """() => {
  const roles = ['button','link','checkbox','radio','tab','switch','slider','menuitem','textbox'];
  const found = [];
  for (const e of document.querySelectorAll('flt-semantics[role], flt-semantics input, flt-semantics textarea')) {
    const role = (e.tagName === 'INPUT' || e.tagName === 'TEXTAREA') ? 'textbox' : e.getAttribute('role');
    if (!roles.includes(role)) continue;
    const r = e.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const name = (e.getAttribute('aria-label') || e.textContent || e.placeholder || '').trim().replace(/\\s+/g, ' ');
    found.push({role, name: name.slice(0, 60), w: Math.round(r.width), h: Math.round(r.height),
                x: Math.round(r.left), y: Math.round(r.top)});
  }
  return found;
}"""


async def audit(url: str, chrome: str | None) -> list[tuple[str, str, list[dict]]]:
    """Her ekran için (cihaz, ekran adı, etkileşimli öğeler) döndürür."""
    rows = []
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(executable_path=chrome)
        for screens, device, label in ((PHONE_SCREENS, PHONE, "telefon"), (DESKTOP_SCREENS, DESKTOP, "masaüstü")):
            async for name, page in visit(browser, url, screens, device):
                await enable_semantics(page)
                rows.append((label, name, await page.evaluate(COLLECT)))
        await browser.close()
    return rows


def render(rows: list[tuple[str, str, list[dict]]]) -> tuple[str, int]:
    """Adı olmayan öğeleri Markdown tablosuna çevirir; (metin, adsız öğe sayısı) döndürür."""
    unnamed = [(device, screen, item) for device, screen, items in rows for item in items if not item["name"]]
    total = sum(len(items) for _, _, items in rows)
    text = ["# Erişilebilirlik denetimi", "",
            f"Bu dosyayı `python -m tools.ux_a11y` üretir; elle düzenlenmez. Tarih: {date.today().isoformat()}.", "",
            f"Taranan ekran: **{len(rows)}**, etkileşimli öğe: **{total}**, adı olmayan öğe: **{len(unnamed)}**.", "",
            ("Adı olmayan öğe ekran okuyucuda yalnızca \"buton\" diye okunur. Flutter'da çözüm: `IconButton` için "
             "`tooltip:`, metin kutusu için `InputDecoration(labelText: ...)` ya da `Semantics(label: ...)`. "
             "Ekran adları `EKRANLAR.md` ile aynıdır."), ""]
    if unnamed:
        text += ["| Cihaz | Ekran | Rol | Konum (x, y) | Boyut |", "|---|---|---|---|---|"]
        text += [f"| {d} | `{s}` | {i['role']} | {i['x']}, {i['y']} | {i['w']}x{i['h']} |" for d, s, i in unnamed]
    else:
        text.append("Bulgu yok.")
    return "\n".join(text) + "\n", len(unnamed)


if __name__ == "__main__":
    args = arguments()
    report, count = render(asyncio.run(audit(args.url, args.chrome)))
    OUTPUT.write_text(report, encoding="utf-8")
    print(f"Adı olmayan öğe: {count}. Rapor: {OUTPUT.relative_to(ROOT)}")
