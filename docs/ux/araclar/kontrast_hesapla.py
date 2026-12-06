"""Uygulamanın renk kontrastını WCAG 2.1 ölçütüne göre ölçer; renkleri doğrudan uygulama kodundan okur.

Neden: Göz kararı "okunuyor" demek yetmez. WCAG normal yazı için en az 4.5:1, büyük yazı (24px ya da 18.5px kalın)
ve anlam taşıyan simge, form kutusu kenarı gibi arayüz parçaları için en az 3:1 kontrast ister.

Neden renkleri koddan okuyor: Renkler app/lib/theme/app_theme.dart dosyasında tanımlı. Betik bu dosyayı her
çalıştığında yeniden okur; tasarımcı bir rengi değiştirirse rapor kendiliğinden güncellenir, elle kopyalanan
renk listesi eskimez.

Kullanım (kök klasörde):  python docs/ux/araclar/kontrast_hesapla.py
Çıktı: ekrana özet ve docs/ux/2-tasarim-sistemi/kontrast-raporu.md
"""
from __future__ import annotations

import re
from pathlib import Path

KOK = Path(__file__).resolve().parents[3]
TEMA = KOK / "app" / "lib" / "theme" / "app_theme.dart"
RAPOR = Path(__file__).resolve().parents[1] / "2-tasarim-sistemi" / "kontrast-raporu.md"

RENK = r"(?:const\s+)?Color\(0x([0-9A-Fa-f]{8})\)"


def hex_renk(argb: str) -> str:
    """Flutter'ın 0xAARRGGBB biçimini #RRGGBB'ye çevirir (saydamlık baytı atılır; temadaki renkler opak)."""
    return "#" + argb[2:].upper()


def temayi_oku() -> dict[str, str]:
    """app_theme.dart'tan renkleri okur. Anahtar örnekleri: 'Brand.navy', 'acik.need', 'koyu.surface'."""
    kod = TEMA.read_text(encoding="utf-8")
    renkler: dict[str, str] = {"white": "#FFFFFF"}

    # 1) Brand sınıfı: static const navy = Color(0xFF154472);
    for ad, deger in re.findall(rf"static const (\w+) = {RENK};", kod):
        renkler[f"Brand.{ad}"] = hex_renk(deger)

    def coz(ifade: str, tonlar: dict[str, str]) -> str | None:
        """Bir Dart ifadesini (Brand.navy, Colors.white, tones.give, Color(0x...)) renge çevirir."""
        ifade = ifade.strip()
        if m := re.fullmatch(RENK, ifade):
            return hex_renk(m.group(1))
        if ifade.startswith("Brand."):
            return renkler.get(ifade)
        if ifade == "Colors.white":
            return "#FFFFFF"
        if ifade.startswith("tones."):
            return tonlar.get(ifade.removeprefix("tones."))
        return None

    # 2) Tones.light ve Tones.dark: anlam renkleri (give, need, done, muted, line...)
    tonlar = {}
    for kip, etiket in (("light", "acik"), ("dark", "koyu")):
        blok = re.search(rf"static const {kip} = Tones\((.*?)\);", kod, re.S).group(1)
        tonlar[etiket] = {}
        for ad, ifade in re.findall(r"(\w+):\s*([^,\n]+),", blok):
            if (deger := coz(ifade, {})) is not None:
                tonlar[etiket][ad] = deger
                renkler[f"{etiket}.{ad}"] = deger

    # 3) ColorScheme alanları: "surface: dark ? A : B," biçimindeki satırlar; tek değerli satırlar da olur.
    sema = re.search(r"\.copyWith\((.*?)\);\n\s+final base", kod, re.S).group(1)
    for ad, ifade in re.findall(r"(\w+):\s*([^\n]+?),\n", sema):
        if m := re.fullmatch(r"dark \? (.+?) : (.+)", ifade.strip()):
            for etiket, parca in (("koyu", m.group(1)), ("acik", m.group(2))):
                if (deger := coz(parca, tonlar[etiket])) is not None:
                    renkler[f"{etiket}.{ad}"] = deger
        else:
            for etiket in ("acik", "koyu"):
                if (deger := coz(ifade, tonlar[etiket])) is not None:
                    renkler[f"{etiket}.{ad}"] = deger
    return renkler


# Ölçülecek çiftler: (açıklama, ön renk, arka renk, gereken oran, koddaki yeri).
# "{t}" yazan yerler açık ve koyu tema için ayrı ayrı ölçülür. "#..." ile başlayanlar kodda sabit yazılmış renklerdir.
CIFTLER = [
    ("Ana yazı / sayfa zemini", "{t}.onSurface", "{t}.surface", 4.5, "app_theme.dart"),
    ("Ana yazı / kart", "{t}.onSurface", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("İkincil yazı (muted) / sayfa zemini", "{t}.muted", "{t}.surface", 4.5, "app_theme.dart"),
    ("İkincil yazı (muted) / kart", "{t}.muted", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("Birincil buton yazısı / buton", "{t}.onPrimary", "{t}.primary", 4.5, "app_theme.dart"),
    ("Bağış (veren) yazısı / kart", "{t}.give", "{t}.surfaceContainerLowest", 4.5, "app_theme.dart"),
    ("Bağış etiketi yazısı / etiket zemini", "{t}.give", "{t}.giveSoft", 4.5, "Pill, listing_card.dart"),
    ("İhtiyaç (alan) yazısı / kart", "{t}.need", "{t}.surfaceContainerLowest", 4.5, "request_page.dart: \"Alan\""),
    ("İhtiyaç etiketi yazısı / etiket zemini", "{t}.need", "{t}.needSoft", 4.5, "Pill, listing_card.dart"),
    ("Teslim edildi yazısı / zemini", "{t}.done", "{t}.doneSoft", 4.5, "Pill.request"),
    ("Hata yazısı / kart", "{t}.error", "{t}.surfaceContainerLowest", 4.5, "Hesabımı kapat, hata metinleri"),
    ("Form kutusu kenarı / sayfa zemini (arayüz parçası)", "{t}.line", "{t}.surface", 3.0,
     "inputDecorationTheme.enabledBorder"),
    ("Kart kenarı / sayfa zemini (süs, şart yok)", "{t}.line", "{t}.surface", 1.0, "cardTheme"),
    ("Hero 'Fazlam var' beyaz yazı / lacivert", "#FFFFFF", "Brand.navy", 4.5, "hero_panel.dart:40"),
    ("Hero 'İhtiyacım var' koyu yazı / turuncu", "#2B1603", "Brand.orange", 4.5, "hero_panel.dart:50"),
    ("Okunmamış sayısı rozeti: beyaz yazı / turuncu", "#FFFFFF", "Brand.orange", 4.5,
     "app_shell.dart:217, request_tile.dart:49 (Badge varsayılan yazı rengi beyaz)"),
    ("Rozet simgesi turuncu / kart (anlam taşıyan simge)", "Brand.orange", "acik.surfaceContainerLowest", 3.0,
     "user_page.dart:138"),
    ("Harita iğnesi beyaz simge / yeşil (simge)", "#FFFFFF", "Brand.green", 3.0, "meeting_panel.dart:65, map_box.dart"),
]


def kanal(c: float) -> float:
    """sRGB kanal değerini (0-1) ışık şiddetine çevirir (WCAG formülü)."""
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def parlaklik(hex_: str) -> float:
    """#RRGGBB -> göreli parlaklık (0 siyah, 1 beyaz)."""
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * kanal(r) + 0.7152 * kanal(g) + 0.0722 * kanal(b)


def oran(a: str, b: str) -> float:
    """İki renk arası kontrast: (açık + 0.05) / (koyu + 0.05)."""
    l1, l2 = sorted((parlaklik(a), parlaklik(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def main() -> None:
    renkler = temayi_oku()
    satirlar, kalan = [], []
    for aciklama, on, arka, gereken, yer in CIFTLER:
        temalar = (("acik", "Açık"), ("koyu", "Koyu")) if "{t}" in on + arka else ((None, "-"),)
        for etiket, tema_adi in temalar:
            on_ad, arka_ad = (x.replace("{t}", etiket or "") for x in (on, arka))
            on_hex = on_ad if on_ad.startswith("#") else renkler[on_ad]
            arka_hex = arka_ad if arka_ad.startswith("#") else renkler[arka_ad]
            o = oran(on_hex, arka_hex)
            gecti = o >= gereken
            if not gecti:
                kalan.append(f"{aciklama} ({tema_adi})")
            sonuc = "✅ Geçti" if gecti else "❌ Kaldı"
            satirlar.append(f"| {aciklama} | {tema_adi} | `{on_hex}` | `{arka_hex}` | **{o:.2f}:1** | {gereken}:1 | {sonuc} | {yer} |")
            print(f"{'GEÇTİ' if gecti else 'KALDI':5} {o:5.2f}:1 (gereken {gereken})  {aciklama} [{tema_adi}]")

    RAPOR.parent.mkdir(parents=True, exist_ok=True)
    RAPOR.write_text(
        "# Kontrast raporu (otomatik üretildi)\n\n"
        "Bu dosyayı `docs/ux/araclar/kontrast_hesapla.py` üretir; renkleri `app/lib/theme/app_theme.dart` dosyasından "
        "okur. Elle düzenleme; renk değişirse betiği yeniden çalıştır.\n\n"
        "WCAG 2.1 AA: normal yazı **4.5:1**; büyük yazı, anlam taşıyan simge ve form kutusu kenarı **3:1**.\n\n"
        "| Kullanım | Tema | Ön | Arka | Oran | Gereken | Sonuç | Kodda |\n|---|---|---|---|---|---|---|---|\n"
        + "\n".join(satirlar)
        + "\n\n**Kalan çiftler:** " + (", ".join(kalan) if kalan else "yok") + "\n",
        encoding="utf-8")
    print(f"\n{len(satirlar)} ölçüm, {len(kalan)} kalan. Rapor: {RAPOR.relative_to(KOK)}")


if __name__ == "__main__":
    main()
