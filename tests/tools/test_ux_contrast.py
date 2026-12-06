"""tools/ux_contrast.py testleri: WCAG hesabı doğru mu, tema dosyası hâlâ okunabiliyor mu.

Araç renkleri app/lib/theme/app_theme.dart dosyasından metin olarak okur. Tema dosyasının biçimi değişirse araç ya
hata verir ya da bazı renkleri sessizce atlayabilir; bu testler ikisini de yakalar. Rapor yalnız geçici klasöre yazılır,
depodaki docs/ux/KONTRAST.md değişmez (sunucudaki çalışma kopyası "kirli" sayılmasın diye).
"""
from __future__ import annotations

import pytest

from tools import ux_contrast


@pytest.mark.parametrize(("a", "b", "expected"), [
    ("#000000", "#FFFFFF", 21.0),     # en yüksek kontrast
    ("#FFFFFF", "#FFFFFF", 1.0),      # aynı renk
    ("#767676", "#FFFFFF", 4.54),     # beyaz zeminde AA sınırını geçen en açık gri (bilinen değer)
])
def test_contrast_matches_known_wcag_values(a, b, expected):
    """Hesap, WCAG'ın bilinen örnek değerlerini verir ve renk sırasından etkilenmez."""
    assert ux_contrast.contrast(a, b) == pytest.approx(expected, abs=0.01)
    assert ux_contrast.contrast(b, a) == pytest.approx(expected, abs=0.01)


def test_theme_is_read_completely():
    """Brand renkleri ve her iki temanın ölçümde kullanılan bütün renkleri okunur."""
    colors = ux_contrast.read_theme()
    for name in ("navy", "orange", "green", "red"):
        assert colors[f"Brand.{name}"].startswith("#")
    needed = {key.replace("{t}", mode) for _, fg, bg, _, _ in ux_contrast.PAIRS for key in (fg, bg)
              for mode in ("light", "dark") if not key.startswith("#")}
    assert needed - colors.keys() == set()


def test_report_lists_every_pair_for_both_themes(tmp_path):
    """Rapor her çifti (temaya bağlı olanları iki kez) içerir ve yalnız verilen yola yazılır."""
    output = tmp_path / "KONTRAST.md"
    failed = ux_contrast.main(output)
    text = output.read_text(encoding="utf-8")
    themed = sum("{t}" in fg + bg for _, fg, bg, _, _ in ux_contrast.PAIRS)
    rows = [line for line in text.splitlines() if line.startswith("| ") and "`#" in line]
    assert len(rows) == themed * 2 + (len(ux_contrast.PAIRS) - themed)
    assert text.count("❌ Kaldı") == failed


def test_windows_line_endings_are_read(tmp_path):
    """Tema dosyası Windows satır sonlarıyla (CRLF) kaydedilmiş olsa da aynı renkler okunur."""
    crlf = tmp_path / "app_theme.dart"
    crlf.write_bytes(ux_contrast.THEME.read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8"))
    assert ux_contrast.read_theme(crlf) == ux_contrast.read_theme()
