"""Sunucu ile uygulama arasındaki sözleşme testleri: ikisinin aynı adları kullandığını denetler.

Neden gerekli: Sunucu (api/) Python, uygulama (app/) Dart ile yazılır ve birbirinin kodunu çalıştırmaz. Sunucu
"rozet simgesi: medal" ya da "bildirim hedefi: request" dediğinde uygulama bu adı tanımıyorsa hiçbir test kırılmaz,
ama kullanıcı boş kutu simgesi görür ya da dokunduğu bildirim hiçbir yere gitmez. Bu testler Dart dosyalarını metin
olarak okuyup sunucunun kataloğuyla karşılaştırır; biri bir tarafı değiştirip diğerini unutursa test kırılır.
"""
from __future__ import annotations

import re
from pathlib import Path

from api.config.catalog import BADGES, SAFE_POINT_TYPES
from api.config.messages import DB_CONSTRAINTS, ERRORS, NOTIFICATIONS

ROOT = Path(__file__).resolve().parents[2]
API = ROOT / "api"
APP = ROOT / "app" / "lib"


def read(path: Path) -> str:
    """Kaynak dosyayı okur; Windows satır sonları (CRLF) da aynı sonucu versin diye LF'ye çevirir."""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def app_icon_names() -> set[str]:
    """app/lib/core/icons.dart içindeki `'ad': Icons.xxx` eşlemesinin anahtarları (uygulamanın tanıdığı simgeler)."""
    code = read(APP / "core" / "icons.dart")
    table = code.split("const _icons", 1)[1].split("};", 1)[0]
    return set(re.findall(r"'([\w-]+)':\s*Icons\.", table))


def app_category_picker() -> list[str]:
    """Yönetici kategori formunda seçilebilen simge adları (icons.dart, categoryIcons listesi)."""
    code = read(APP / "core" / "icons.dart")
    block = code.split("const categoryIcons", 1)[1].split("];", 1)[0]
    return re.findall(r"'([\w-]+)'", block)


def app_notification_routes() -> set[str]:
    """Uygulamanın dokununca bir sayfa açtığı bildirim hedef türleri (models/trust.dart, Notice.route)."""
    code = read(APP / "models" / "trust.dart")
    switch = code.split("get route => switch (targetType)", 1)[1].split("};", 1)[0]
    return set(re.findall(r"'(\w+)'\s*=>", switch))


def python_sources() -> str:
    """api/ altındaki bütün Python kodu tek metin olarak (yorumlar dahil; aranan kalıplar yorumda geçmez)."""
    return "\n".join(read(p) for p in API.rglob("*.py"))


def test_every_catalogue_icon_has_an_app_icon(world):
    """Rozet, güvenli nokta türü ve kategori simgelerinin hepsi uygulamada çizilebilir.

    Uygulama tanımadığı simge adında yedek olarak kutu simgesi gösterir (iconFor); kullanıcı için anlamsızdır.
    Kategoriler veritabanında durduğu için meta ucundan, gerçek istemcinin gördüğü haliyle okunur.
    """
    known = app_icon_names()
    meta = world.client.get("/api/v1/meta").json()
    wanted = {f"rozet {code}": badge["icon"] for code, badge in BADGES.items()}
    wanted |= {f"güvenli nokta {code}": code for code in SAFE_POINT_TYPES}
    wanted |= {f"kategori {c['code']}": c["icon"] for c in meta["categories"]}
    missing = {where: icon for where, icon in wanted.items() if icon not in known}
    assert missing == {}, f"Uygulamada karşılığı olmayan simgeler (app/lib/core/icons.dart): {missing}"


def test_admin_icon_picker_only_offers_drawable_icons():
    """Yönetici kategori eklerken yalnız uygulamanın çizebildiği simgeleri seçebilir ve listede tekrar yoktur."""
    picker = app_category_picker()
    assert len(picker) == len(set(picker)), "categoryIcons listesinde aynı simge iki kez var"
    assert set(picker) <= app_icon_names(), set(picker) - app_icon_names()


def test_every_notification_target_opens_a_screen():
    """Sunucunun bildirimlere yazdığı her hedef türü (request, listing, profile, verify) uygulamada bir sayfa açar.

    Hedef türü uygulamada tanınmazsa kullanıcı bildirime dokunur ve hiçbir şey olmaz (Notice.route null döner).
    """
    code = python_sources()
    targets = set()
    # notify(ctx, kişi, "tür", ("hedef", id), ...) ve notify_once(...) çağrılarını parantez sayarak sonuna kadar
    # okur, içindeki ("hedef", ...) ikilisini alır. Hedefsiz çağrı (ör. notify'ın kendi tanımı) atlanır.
    for start in re.finditer(r"\bnotify(?:_once)?\(", code):
        depth, end = 1, start.end()
        while depth and end < len(code):
            depth += {"(": 1, ")": -1}.get(code[end], 0)
            end += 1
        if found := re.search(r"\(\s*\"(\w+)\"\s*,", code[start.end():end]):
            targets.add(found.group(1))
    assert targets, "Bildirim hedefi bulunamadı: notify çağrılarının biçimi değişmiş olabilir"
    unknown = targets - app_notification_routes()
    assert unknown == set(), f"Uygulamanın açamadığı bildirim hedefleri: {unknown}"


def test_every_notification_has_a_turkish_title_and_body():
    """Her bildirim türünün başlığı ve gövdesi dolu; gövde yer tutucusu dışında boş metin yok."""
    for kind, text in NOTIFICATIONS.items():
        assert text["title"].strip() and text["body"].strip(), kind
        assert re.fullmatch(r"[a-z_]+\.[a-z_]+", kind), f"bildirim türü adı biçim dışı: {kind}"


def test_every_error_the_server_raises_has_a_message():
    """Kodda fırlatılan her hata anahtarının ERRORS içinde Türkçe mesajı var.

    Anahtar eksikse kullanıcı anlamlı bir mesaj yerine sunucu hatası (500) görür; bu test bunu yazılırken yakalar.
    """
    used = set(re.findall(r"AppError\(\s*\"([a-z_]+\.[a-z_]+)\"", python_sources()))
    assert used, "AppError çağrısı bulunamadı: arama kalıbı güncellenmeli"
    assert used - ERRORS.keys() == set(), f"Mesajı olmayan hata anahtarları: {used - ERRORS.keys()}"
    assert set(DB_CONSTRAINTS.values()) <= ERRORS.keys(), set(DB_CONSTRAINTS.values()) - ERRORS.keys()


def test_error_codes_the_app_checks_exist_on_the_server():
    """Uygulamanın özel davrandığı hata kodları (ör. askıya alınan hesapta oturumu kapatmak) sunucuda gerçekten var.

    Sunucu bir hata kodunun adını değiştirirse uygulamadaki karşılaştırma sessizce çalışmaz hâle gelir.
    """
    prefixes = {key.split(".")[0] for key in ERRORS}
    app_code = "\n".join(read(p) for p in APP.rglob("*.dart"))
    literals = {lit for lit in re.findall(r"'([a-z_]+\.[a-z_]+)'", app_code)
                if lit.split(".")[0] in prefixes and not lit.endswith(".dart")}
    unknown = literals - ERRORS.keys()
    assert unknown == set(), f"Uygulamada geçen ama sunucuda olmayan hata kodları: {unknown}"


def test_badge_texts_tell_the_real_rule():
    """Rozet açıklaması kuraldaki sayıyı söyler: kural 5 bağış diyorsa metin de 5 der.

    Kural değişip metin unutulursa kullanıcı yanlış hedefe çalışır ("5 bağış yaptım, neden rozet yok?").
    """
    for code, badge in BADGES.items():
        rule, text = badge["rule"], badge["text"]
        if rule["type"] in ("given_total", "given_category"):
            expected = "İlk" if rule["min"] == 1 else str(rule["min"])
            assert expected in text, f"{code}: kural {rule['min']}, metin '{text}'"
        elif rule["type"] == "rating":
            assert str(rule["min_count"]) in text and str(rule["min_avg"]) in text, f"{code}: '{text}'"
