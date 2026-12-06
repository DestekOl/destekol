"""Uygulamanın renk kontrastını WCAG 2.1 ölçütüne göre ölçer; renkleri doğrudan uygulama temasından okur.

WCAG normal yazı için en az 4.5:1, büyük yazı ve anlam taşıyan simge ya da form kutusu kenarı gibi arayüz parçaları
için en az 3:1 kontrast ister. Renkler app/lib/theme/app_theme.dart dosyasından her çalışmada yeniden okunur, yani tema
değişince rapor da kendiliğinden güncellenir; elle kopyalanmış bir renk listesi eskimez.

Kullanım: python -m tools.ux_contrast          (yalnız Python gerekir)
Çıktı: docs/ux/KONTRAST.md ve ekranda özet.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEME = ROOT / "app" / "lib" / "theme" / "app_theme.dart"
OUTPUT = ROOT / "docs" / "ux" / "KONTRAST.md"

# Flutter renk yazımı: Color(0xAARRGGBB), başında isteğe bağlı const.
COLOR = r"(?:const\s+)?Color\(0x([0-9A-Fa-f]{8})\)"

# Ölçülecek çiftler: (kullanım, ön renk, arka renk, gereken oran, koddaki yeri).
# "{t}" yazan çiftler açık ("light") ve koyu ("dark") tema için ayrı ayrı ölçülür. "#" ile başlayan renkler kodda sabit
# yazılmış değerlerdir; "Brand." ile başlayanlar Brand sınıfından okunur.
PAIRS: list[tuple[str, str, str, float, str]] = [
    ("Ana yazı / sayfa zemini", "{t}.onSurface", "{t}.surface", 4.5, "app_theme.dart"),
    ("Ana yazı / kart", "{t}.onSurface", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("İkincil yazı (muted) / sayfa zemini", "{t}.muted", "{t}.surface", 4.5, "app_theme.dart"),
    ("İkincil yazı (muted) / kart", "{t}.muted", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("Birincil buton yazısı / buton", "{t}.onPrimary", "{t}.primary", 4.5, "app_theme.dart"),
    ("Bağış (veren) yazısı / kart", "{t}.give", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("Bağış etiketi yazısı / etiket zemini", "{t}.give", "{t}.giveSoft", 4.5, "Pill"),
    ("İhtiyaç (alan) yazısı / kart", "{t}.need", "{t}.surfaceContainerLowest", 4.5, "request_page.dart: \"Alan\""),
    ("İhtiyaç etiketi yazısı / etiket zemini", "{t}.need", "{t}.needSoft", 4.5, "Pill"),
    ("Teslim edildi yazısı / zemini", "{t}.done", "{t}.doneSoft", 4.5, "Pill.request"),
    ("Hata yazısı / kart", "{t}.error", "{t}.surfaceContainerLowest", 4.5, "hata metinleri, Hesabımı kapat"),
    ("Form kutusu kenarı / sayfa zemini (arayüz parçası)", "{t}.line", "{t}.surface", 3.0,
     "inputDecorationTheme.enabledBorder"),
    ("Kart kenarı / sayfa zemini (süs, şart yok)", "{t}.line", "{t}.surface", 1.0, "cardTheme"),
    ("'Fazlam var' beyaz yazı / lacivert", "#FFFFFF", "Brand.navy", 4.5, "hero_panel.dart"),
    ("'İhtiyacım var' koyu yazı / turuncu", "#2B1603", "Brand.orange", 4.5, "hero_panel.dart"),
    ("Okunmamış sayısı: beyaz yazı / turuncu", "#FFFFFF", "Brand.orange", 4.5,
     "app_shell.dart, request_tile.dart (Badge yazısı varsayılan olarak beyaz)"),
    ("Rozet simgesi turuncu / kart (anlam taşıyan simge)", "Brand.orange", "light.surfaceContainerLowest", 3.0,
     "user_page.dart"),
    ("Harita iğnesi beyaz simge / yeşil (simge)", "#FFFFFF", "Brand.green", 3.0, "meeting_panel.dart, map_box.dart"),
]


def _hex(argb: str) -> str:
    """Flutter'ın 0xAARRGGBB değerini #RRGGBB'ye çevirir. Saydamlık baytı atılır: temadaki renkler opaktır."""
    return "#" + argb[2:].upper()


def _resolve(expression: str, brand: dict[str, str], tones: dict[str, str]) -> str | None:
    """Bir Dart ifadesini (Color(0x...), Brand.navy, Colors.white, tones.give) renge çevirir; tanımazsa None."""
    expression = expression.strip()
    if match := re.fullmatch(COLOR, expression):
        return _hex(match.group(1))
    if expression.startswith("Brand."):
        return brand.get(expression)
    if expression == "Colors.white":
        return "#FFFFFF"
    if expression.startswith("tones."):
        return tones.get(expression.removeprefix("tones."))
    return None


def _block(code: str, pattern: str, what: str) -> str:
    """Desenin yakaladığı bölümü döndürür. Bulamazsa tema dosyasının biçiminin değiştiğini açıkça söyler."""
    match = re.search(pattern, code, re.DOTALL)
    if match is None:
        raise ValueError(f"{THEME.name} içinde {what} bulunamadı; tema dosyasının biçimi değişmiş, "
                         f"tools/ux_contrast.py güncellenmeli.")
    return match.group(1)


def read_theme(path: Path = THEME) -> dict[str, str]:
    """Temadaki renkleri okur. Anahtar örnekleri: 'Brand.navy', 'light.need', 'dark.surface'."""
    code = path.read_text(encoding="utf-8").replace("\r\n", "\n")   # Windows satır sonu da okunur
    colors: dict[str, str] = {}

    # 1) Brand sınıfı: static const navy = Color(0xFF154472);
    brand_block = _block(code, r"abstract final class Brand \{(.*?)\n\}", "Brand sınıfı")
    for name, value in re.findall(rf"static const (\w+) = {COLOR};", brand_block):
        colors[f"Brand.{name}"] = _hex(value)

    # 2) Tones.light ve Tones.dark: anlam renkleri (give, need, done, muted, line...)
    tones: dict[str, dict[str, str]] = {}
    for mode in ("light", "dark"):
        block = _block(code, rf"static const {mode} = Tones\((.*?)\);", f"Tones.{mode}")
        tones[mode] = {}
        for name, expression in re.findall(r"(\w+):\s*([^,\n]+),", block):
            if (value := _resolve(expression, colors, {})) is not None:
                tones[mode][name] = colors[f"{mode}.{name}"] = value

    # 3) ColorScheme alanları: "surface: dark ? A : B," satırları ya da her iki temada aynı tek değer.
    scheme = _block(code, r"\.copyWith\((.*?)\);\n\s+final base", "ColorScheme.copyWith")
    for name, expression in re.findall(r"(\w+):\s*([^\n]+?),\n", scheme):
        if match := re.fullmatch(r"dark \? (.+?) : (.+)", expression.strip()):
            for mode, part in (("dark", match.group(1)), ("light", match.group(2))):
                if (value := _resolve(part, colors, tones[mode])) is not None:
                    colors[f"{mode}.{name}"] = value
        else:
            for mode in ("light", "dark"):
                if (value := _resolve(expression, colors, tones[mode])) is not None:
                    colors[f"{mode}.{name}"] = value
    return colors


def _channel(c: float) -> float:
    """sRGB kanal değerini (0-1) ışık şiddetine çevirir (WCAG formülü)."""
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(color: str) -> float:
    """#RRGGBB rengin göreli parlaklığı: 0 siyah, 1 beyaz."""
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a: str, b: str) -> float:
    """İki renk arasındaki kontrast oranı: (açık + 0.05) / (koyu + 0.05). 1 ile 21 arasıdır."""
    light, dark = sorted((luminance(a), luminance(b)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def measure(colors: dict[str, str]) -> list[dict]:
    """PAIRS listesindeki her çifti ölçer. Her satır: kullanım, tema, ön, arka, oran, gereken, geçti mi, yer."""
    rows = []
    for usage, fg, bg, required, where in PAIRS:
        modes = ("light", "dark") if "{t}" in fg + bg else (None,)
        for mode in modes:
            fg_key, bg_key = (x.replace("{t}", mode or "") for x in (fg, bg))
            fg_hex = fg_key if fg_key.startswith("#") else colors[fg_key]
            bg_hex = bg_key if bg_key.startswith("#") else colors[bg_key]
            ratio = contrast(fg_hex, bg_hex)
            rows.append({"usage": usage, "mode": {"light": "Açık", "dark": "Koyu"}.get(mode, "-"), "fg": fg_hex,
                         "bg": bg_hex, "ratio": ratio, "required": required, "passed": ratio >= required,
                         "where": where})
    return rows


def render(rows: list[dict]) -> str:
    """Ölçümleri Markdown rapora çevirir."""
    lines = [f"| {r['usage']} | {r['mode']} | `{r['fg']}` | `{r['bg']}` | **{r['ratio']:.2f}:1** | {r['required']}:1 "
             f"| {'✅ Geçti' if r['passed'] else '❌ Kaldı'} | {r['where']} |" for r in rows]
    failed = [f"{r['usage']} ({r['mode']})" for r in rows if not r["passed"]]
    return ("# Kontrast raporu\n\n"
            "Bu dosyayı `python -m tools.ux_contrast` üretir; renkleri `app/lib/theme/app_theme.dart` dosyasından "
            "okur. Elle düzenlenmez; tema değişince komut yeniden çalıştırılır.\n\n"
            "WCAG 2.1 AA: normal yazı **4.5:1**; büyük yazı, anlam taşıyan simge ve form kutusu kenarı **3:1**.\n\n"
            "| Kullanım | Tema | Ön | Arka | Oran | Gereken | Sonuç | Kodda |\n|---|---|---|---|---|---|---|---|\n"
            + "\n".join(lines)
            + f"\n\n**Sonuç:** {len(rows)} ölçüm, {len(failed)} kalan"
            + (": " + ", ".join(failed) if failed else "") + ".\n")


def main(output: Path = OUTPUT) -> int:
    """Temayı okur, ölçer, raporu yazar. Kalan çift sayısını döndürür (bilgi içindir; çıkış kodu 0'dır)."""
    rows = measure(read_theme())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(rows), encoding="utf-8")
    for r in rows:
        print(f"{'GEÇTİ' if r['passed'] else 'KALDI'} {r['ratio']:5.2f}:1 (gereken {r['required']})  "
              f"{r['usage']} [{r['mode']}]")
    failed = sum(not r["passed"] for r in rows)
    shown = output.relative_to(ROOT) if output.is_relative_to(ROOT) else output
    print(f"\n{len(rows)} ölçüm, {failed} kalan. Rapor: {shown}")
    return failed


if __name__ == "__main__":
    main()
