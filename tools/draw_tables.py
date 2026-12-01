"""Her tabloyu örnek satırlarıyla, yazdırılabilir A4 sayfalar halinde çizer (docs/tablolar.html).

Satırlar uydurma değildir: geçici bir veritabanında gerçek API üzerinden kısa bir hikâye oynatılır, yani bütün sayaçlar, stok
değerleri ve durumlar trigger'ların gerçekten ürettiği değerlerdir. Sunumda tabloları göstermek için kullanılır.

Kullanım: python -m tools.draw_tables        (requirements-dev.txt gerekir)
"""
from __future__ import annotations

import html
import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "tablolar.html"
# Bir tabloda en çok kaç örnek satır çizilir.
MAX_ROWS = 4
# Bu kadar veya daha çok sütunu olan tablolar sayfaya sığmaz: BAND sütunluk parçalara bölünüp alt alta çizilir.
WIDE_FROM = 12
BAND = 7
# Geniş tablolarda örnek satır sayısı (sayfa taşmasın diye daha az).
WIDE_ROWS = 3
# Küçük komşu tablolar sayfada yan yana basılır.
PAIRS = (("tags", "listing_tags"), ("user_badges", "point_rules"))
# Sağlama toplamı kuralına uyan deneme numaraları (gerçek kişiye ait değildir).
VALID_TCKN = "10000000146"
SECOND_TCKN = "10000000078"

# Sayfa grubu -> [(tablo, ne işe yaradığı, sunumda söylenecek açıklama, örnek satırları seçen SQL süzgeci)]
GROUPS: list[tuple[str, list[tuple[str, str, str, str]]]] = [
    ("1. Kullanıcılar", [
        ("users", "Hesaplar: bireysel, kurumsal, yönetici",
         "Veren/alan rolü burada tutulmaz; aynı kişi bir talepte verir, başka bir talepte alır. "
         "points, given_count ve received_count kolonlarını yalnızca tetikleyiciler değiştirir.", "WHERE id IN (2, 3, 4)"),
        ("user_verifications", "Doğrulanmış e-posta, telefon ve öğrenci e-postası",
         "Satır varsa kanal doğrulanmıştır. E-posta ya da telefon değişince tetikleyici satırı siler.", "WHERE user_id IN (2, 3)"),
        ("identity_applications", "T.C. kimlik başvuruları (1:N)",
         "Her başvuru ayrı satırdır: Mehmet'in reddedilen başvurusu geçmişte kalır, özeti silinir. Numara saklanmaz.", ""),
        ("addresses", "Kullanıcının adresleri", "Bir kullanıcının çok adresi olur (1:N), en çok biri varsayılandır.", ""),
        ("verification_codes", "Tek kullanımlık e-posta / SMS / öğrenci kodları",
         "Kodun kendisi değil özeti saklanır; consumed_at doluysa kod kullanılmıştır.", "WHERE user_id = 3"),
    ]),
    ("2. İlanlar", [
        ("categories", "Ana kategoriler", "Her ilanın tek kategorisi vardır (1:N). perishable = 1 ise hijyen beyanı gerekir.", ""),
        ("tags", "Etiketler (anahtar : değer)", "Aynı etiket tek kez saklanır, çok ilan onu paylaşır.", "WHERE id <= 6"),
        ("listing_tags", "İlan - etiket bağlantısı (M:N)",
         "Çok değerli özellik burada çözülür: 1 numaralı ilanın iki rengi iki ayrı satırdır.", "WHERE listing_id <= 2"),
        ("quota_uses", "Haftalık başvuru hakkı kullanımı", "İhtiyaç ilanı ve bağış talebi haktan düşer; bağış yapmak düşmez.", ""),
        ("listings", "Bağış (OFFER) ve ihtiyaç (NEED) ilanları",
         "total_quantity ilk adet, remaining_quantity kalan adet. Talep onaylanınca tetikleyici düşer, iptalde geri ekler.",
         "WHERE id IN (1, 3, 4)"),
    ]),
    ("3. Talep ve teslim", [
        ("requests", "Bir ilana yapılan talepler",
         "Durum akışı: PENDING, APPROVED, DELIVERED (ya da REJECTED / CANCELLED). Talep silinmez.", ""),
        ("handovers", "Teslim kodu: QR ve PIN",
         "Onaylanan talep başına bir satır. used_at dolmadan talep DELIVERED olamaz. İptal edilen talebin kodu silinir.", ""),
        ("safe_points", "Güvenli buluşma noktaları", "Yönetici ekler; sistem iki tarafın ortasına en yakın olanı önerir.", ""),
        ("meetings", "Talebin buluşması (1:1)",
         "NO_SHOW: gelmeyen kişi absent_user_id kolonunda; talep iptal olur ve stok ilana döner.", ""),
        ("messages", "Talep içi mesajlar", "Yalnızca talebin iki tarafı yazabilir; read_at okundu zamanıdır.", ""),
    ]),
    ("4. Güven", [
        ("ratings", "Teslim sonrası karşılıklı puan", "Aynı teslimde kişi başı tek puan: UNIQUE (request_id, rater_id).", ""),
        ("user_badges", "Kazanılan rozetler", "Birleşik anahtar (user_id, code): aynı rozet iki kez verilemez.", ""),
        ("point_rules", "Puan katsayısı", "Teslim tetikleyicisi bu satırı okur: teslim edilen her adet 10 puan.", ""),
        ("reports", "Şikâyetler", "Hedef bir kullanıcı ya da ilan olabilir; aynı konuda tek açık şikâyet.", ""),
    ]),
    ("5. Bildirim ve denetim", [
        ("notifications", "Kullanıcının bildirim kutusu", "target_type + target_id bildirimin neye ait olduğunu gösterir.", "WHERE user_id = 2"),
        ("audit_logs", "Değiştirilemez denetim kaydı", "Kim, ne zaman, ne yaptı. Tetikleyici UPDATE ve DELETE'i reddeder.",
         "WHERE action LIKE 'request.%' OR action LIKE 'meeting.%'"),
    ]),
]

# Sütunların kısa Türkçe anlamları. Yalnız sütunu çok olan (okunması zor) tablolar için yazılmıştır.
MEANING = {
    "users": {
        "account_type": "Bireysel / kurumsal", "organization_name": "Kurum adı", "phone": "Cep telefonu",
        "password_hash": "Tuzlu parola özeti", "token_version": "Artınca eski oturumlar kapanır", "role": "Üye / yönetici",
        "status": "Hesap durumu", "status_reason": "Askıya alma gerekçesi",
        "given_count": "Verdiği adet (tetikleyici)",
        "received_count": "Aldığı adet (tetikleyici)", "points": "Bağış puanı (tetikleyici)",
        "kvkk_accepted_at": "KVKK onay zamanı", "created_at": "Kayıt zamanı", "first_name": "Ad", "last_name": "Soyad",
        "email": "E-posta", "id": "Kimlik numarası",
    },
    "listings": {
        "id": "Kimlik numarası", "owner_id": "İlan sahibi", "kind": "Bağış / ihtiyaç", "category_id": "Kategori", "title": "Başlık",
        "description": "Açıklama", "condition": "Eşyanın durumu", "total_quantity": "İlk adet", "remaining_quantity": "Kalan adet (tetikleyici)",
        "hygiene_confirmed": "Hijyen beyanı", "address_id": "Seçilen adres", "city": "İl (kopya)", "district": "İlçe (kopya)",
        "latitude": "Enlem (kopya)", "longitude": "Boylam (kopya)", "photo_path": "Fotoğraf dosyası", "review_status": "Yönetici onayı",
        "review_note": "Onay / ret notu", "reviewed_by": "Onaylayan yönetici", "reviewed_at": "Onay zamanı", "status": "Yaşam durumu",
        "status_reason": "Kaldırma gerekçesi", "expires_at": "Bitiş zamanı", "created_at": "Açılış zamanı", "updated_at": "Son değişiklik",
    },
    "reports": {
        "id": "Kimlik numarası", "reporter_id": "Şikâyet eden", "target_type": "Hedef türü", "target_id": "Hedefin numarası",
        "subject_user_id": "Şikâyet edilen kişi", "reason": "Neden", "details": "Açıklama", "status": "Durum",
        "resolution": "Sonuç notu", "resolved_by": "Sonuçlandıran yönetici", "created_at": "Açılış", "resolved_at": "Sonuçlanma",
    },
}


# Demo verisinin boş bıraktığı serbest metin alanlarını dolduran güncellemeler (sorgu, parametreler).
DETAILS = (
    ("UPDATE addresses SET neighborhood = ?, line = ? WHERE user_id = ?",
     (("Örnek Mah.", "1. Sk. No: 1", 1), ("Yenişehir Mah.", "12. Sk. No: 4", 2), ("Kardeşler Mah.", "8. Sk. No: 21", 3),
      ("Eskikale Mah.", "Örnek Cd. No: 7", 4))),
    ("UPDATE listings SET description = ?, condition = ? WHERE id = ?",
     (("Az giyildi, temiz.", "GOOD", 1), ("Yazılım dersi için gerekiyor.", None, 3), ("Kuru gıda, 10 kg.", "NEW", 4))),
    ("UPDATE meetings SET meeting_at = strftime('%Y-%m-%dT%H:%M:00.000Z', 'now') WHERE request_id = ?", ((1,),)),
    ("UPDATE messages SET body = ? WHERE id = ?", (("Şimdi gelebilir misiniz?", 1),)),
)


def fill_optional_fields(demo) -> None:
    """Demonun boş bıraktığı serbest metin alanlarını doldurur. Trigger'ın hesapladığı hiçbir değere dokunulmaz."""
    from api.core.database import connect

    conn = connect(demo.settings.database_path)
    for sql, rows in DETAILS:
        conn.executemany(sql, rows)
    conn.close()


def build_story() -> None:
    """Demo verisini, bütün tablolarda örnek satır olana kadar sürdürür (teslim, puan, gelmedi, şikayet gibi)."""
    from api.core.database import connect
    from tools.seed_demo import Demo

    # Hız sınırlayıcı IP'ye göre çalışır, test istemcisine sabit bir IP verilir.
    demo = Demo()
    demo.client._transport.client = ("127.0.0.1", 50000)
    demo.people()
    demo.content()
    call = demo.call
    fill_optional_fields(demo)
    for name in ("ayse", "mehmet"):
        call(name, "GET", "/requests/1/messages")

    code = call("mehmet", "POST", "/verify/edu/send", {"email": "mehmet@cumhuriyet.edu.tr"})["dev_code"]
    call("mehmet", "POST", "/verify/edu/confirm", {"code": code})
    call("ayse", "POST", "/identity", {"tckn": VALID_TCKN, "first_name": "Ayşe", "last_name": "Kaya", "birth_year": 2003})
    call("admin", "POST", "/admin/identity/2/review", {"decision": "APPROVE"})
    # Mehmet'in ilk başvurusu reddedilir, ikincisi incelemede bekler: geçmişin korunduğu görünsün.
    applicant = {"tckn": SECOND_TCKN, "first_name": "Mehmet", "last_name": "Demir", "birth_year": 2002}
    call("mehmet", "POST", "/identity", applicant)
    call("admin", "POST", "/admin/identity/3/review", {"decision": "REJECT", "note": "Ad uyuşmuyor"})
    call("mehmet", "POST", "/identity", applicant)

    # Talep 1 (mont, Ayşe -> Mehmet): QR ile teslim edilir ve karşılıklı puanlanır.
    call("ayse", "POST", "/requests/1/messages", {"body": "Evet, PTT önündeyim."})
    call("ayse", "POST", "/handover", {"code": call("mehmet", "GET", "/requests/1/handover")["payload"]})
    call("mehmet", "POST", "/requests/1/ratings", {"score": 5, "comment": "Çok kibar, zamanında geldi."})
    call("ayse", "POST", "/requests/1/ratings", {"score": 4, "comment": "Teşekkürler."})

    # Talep 2 (erzak kolisi, dernek -> Ayşe): onaylı, teslim bekliyor.
    request = call("ayse", "POST", "/listings/4/requests", {"quantity": 3, "note": "Üç aile için."})["id"]
    call("dernek", "POST", f"/requests/{request}/decision", {"decision": "APPROVE"})
    call("ayse", "POST", f"/requests/{request}/meeting", {"safe_point_id": 2, "meeting_at": "2027-01-15T14:00:00+03:00"})
    # Talep 3 (erzak kolisi, dernek -> Mehmet): Mehmet buluşmaya gelmedi.
    request = call("mehmet", "POST", "/listings/4/requests", {"quantity": 2})["id"]
    call("dernek", "POST", f"/requests/{request}/decision", {"decision": "APPROVE"})
    call("dernek", "POST", f"/requests/{request}/meeting", {"safe_point_id": 1, "meeting_at": "2027-01-15T10:00:00+03:00"})
    conn = connect(demo.settings.database_path)
    conn.execute("UPDATE meetings SET meeting_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-2 hours') WHERE request_id = ?",
                 (request,))
    conn.close()
    call("dernek", "POST", f"/requests/{request}/no-show")
    # Talep 4 (Mehmet'in dizüstü ihtiyacı): Ayşe destek teklif eder, henüz yanıtlanmadı.
    call("ayse", "POST", "/listings/3/requests", {"note": "Kullanmadığım bir dizüstü var."})

    report = call("dernek", "POST", "/reports", {"target_type": "USER", "target_id": 3, "reason": "NO_SHOW",
                                                 "details": "Buluşmaya gelmedi."})["id"]
    call("admin", "POST", f"/admin/reports/{report}/resolve", {"status": "RESOLVED", "note": "Kullanıcı uyarıldı."})
    call("ayse", "POST", "/reports", {"target_type": "LISTING", "target_id": 3, "reason": "OTHER", "details": "Kategori yanlış olabilir."})


class Table:
    """Bir tablonun yapısını (sütun, tür, anahtarlar) ve örnek satırlarını veritabanından okuyup tutar."""

    def __init__(self, conn, name: str, where: str) -> None:
        """Tabloyu veritabanından okur: sütunlar, türler, anahtarlar (PK, FK, UK), toplam satır ve gösterilecek örnek satırlar."""
        self.name = name
        info = conn.execute(f"PRAGMA table_info({name})").fetchall()
        self.columns = [row["name"] for row in info]
        self.types = {row["name"]: row["type"] for row in info}
        self.primary = {row["name"] for row in info if row["pk"]}
        self.foreign = {r["from"]: f"{r['table']}.{r['to'] or 'id'}" for r in conn.execute(f"PRAGMA foreign_key_list({name})")}
        self.unique = set()
        for index in conn.execute(f"PRAGMA index_list({name})"):
            members = [r["name"] for r in conn.execute(f"PRAGMA index_info({index['name']})")]
            if index["unique"] and index["origin"] == "u" and len(members) == 1:
                self.unique.add(members[0])
        self.wide = len(self.columns) >= WIDE_FROM
        self.total = conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
        limit = WIDE_ROWS if self.wide else max(MAX_ROWS, 6 if name in ("tags", "listing_tags", "categories") else 0)
        self.rows = conn.execute(f"SELECT * FROM {name} {where} LIMIT {limit}").fetchall()

    def badge(self, column: str) -> str:
        """Sütunun başlığında gösterilecek PK (birincil), FK (yabancı) ve UK (benzersiz) rozetleri."""
        marks = []
        if column in self.primary:
            marks.append('<b class="k pk">PK</b>')
        if column in self.foreign:
            marks.append('<b class="k fk">FK</b>')
        if column in self.unique:
            marks.append('<b class="k uk">UK</b>')
        return "".join(marks)


def cell(column: str, value) -> str:
    """Bir hücrenin gösterim metni: zamanlar kısaltılır, gizli özetler kırpılır, boş değer NULL olarak işaretlenir."""
    if value is None:
        return '<span class="null">NULL</span>'
    text = str(value)
    if re.fullmatch(r"\d{4}-\d\d-\d\dT.*Z", text):
        text = text[:16].replace("T", " ")
    elif column in ("password_hash", "tc_hash", "code_hash", "token"):
        text = text[:12] + "..."
    elif isinstance(value, float):
        text = f"{value:.4f}"
    elif column == "detail":
        text = text[:60] + ("..." if len(text) > 60 else "")
    return html.escape(text)


def head(table: Table, purpose: str) -> str:
    """Tablo başlığı: ad, amaç ve kaç satırın gösterildiği."""
    shown = f"{len(table.rows)} / {table.total} satır" if len(table.rows) < table.total else f"{table.total} satır"
    return f'<h3><code>{table.name}</code><span>{html.escape(purpose)}</span><i>{shown}</i></h3>'


def grid(table: Table, columns: list[str]) -> str:
    """Tek tablo çizimi: sütunlar her zaman başlık satırındadır, altında örnek satırlar gelir."""
    meaning = MEANING.get(table.name, {})
    top = "".join(f'<th>{table.badge(c)}{c}<small>{table.types[c]}'
                  f'{" &rarr; " + table.foreign[c] if c in table.foreign else ""}</small>'
                  + (f"<em>{html.escape(meaning[c])}</em>" if meaning else "") + "</th>" for c in columns)
    lines = "".join("<tr>" + "".join(f"<td>{cell(c, row[c])}</td>" for c in columns) + "</tr>" for row in table.rows)
    return f"<table{' class=few' if len(columns) <= 3 else ''}><thead>{'<tr>' + top + '</tr>'}</thead><tbody>{lines}</tbody></table>"


def draw(table: Table, purpose: str, note: str) -> str:
    """Bir tabloyu başlığı, çizimi ve açıklama notuyla birlikte bölüm olarak üretir."""
    if table.wide:
        # Sütun sayfa genişliğine sığmıyor: altta devam edilir, anahtar sütun her parçada tekrarlanır ki satırlar izlenebilsin.
        key, rest = table.columns[0], table.columns[1:]
        bands = -(-len(rest) // BAND)
        size = -(-len(rest) // bands)
        parts = [rest[n:n + size] for n in range(0, len(rest), size)]
        body = "".join(f'<div class="part">{table.name}: parça {n} / {len(parts)}</div>' + grid(table, [key, *part])
                       for n, part in enumerate(parts, 1))
    else:
        body = grid(table, table.columns)
    return f'<section class="tbl">{head(table, purpose)}{body}<p>{html.escape(note)}</p></section>'


# --- ilişki haritası: tablo adı -> (x, y) konumu. Her çizgi (ana tablo, alt tablo, yol, etiket konumu, etiket) bilgisidir ---
BOX_W, BOX_H = 170, 40
BOXES = {
    "addresses": (10, 20), "verification_codes": (10, 75), "user_verifications": (10, 130), "identity_applications": (10, 185),
    "quota_uses": (10, 240), "notifications": (10, 295), "user_badges": (10, 350), "reports": (10, 405), "audit_logs": (10, 460),
    "users": (290, 240),
    "categories": (560, 30), "listings": (560, 240), "listing_tags": (830, 30), "tags": (1070, 30),
    "requests": (830, 240),
    "handovers": (1070, 140), "meetings": (1070, 240), "messages": (1070, 340), "ratings": (1070, 440),
    "safe_points": (830, 140), "point_rules": (290, 450),
}


def _mid(name: str, side: str) -> tuple[int, int]:
    """Kutunun kenar ortasının koordinatı (l: sol, r: sağ, t: üst, b: alt)."""
    x, y = BOXES[name]
    return {"l": (x, y + BOX_H // 2), "r": (x + BOX_W, y + BOX_H // 2), "t": (x + BOX_W // 2, y),
            "b": (x + BOX_W // 2, y + BOX_H)}[side]


def _edge(parent: str, ps: str, child: str, cs: str, many: str = "N", bend: int | None = None, text: str = "") -> str:
    """İki kutu arasında dik açılı bir ilişki çizgisi ve uçlarına kardinalite (1 ve N) etiketi çizer."""
    (x1, y1), (x2, y2) = _mid(parent, ps), _mid(child, cs)
    if ps in "lr" and cs in "lr":
        mx = bend if bend is not None else (x1 + x2) // 2
        path = f"M{x1},{y1} H{mx} V{y2} H{x2}"
    elif ps in "tb" and cs in "tb":
        my = bend if bend is not None else (y1 + y2) // 2
        path = f"M{x1},{y1} V{my} H{x2} V{y2}"
    else:
        path = f"M{x1},{y1} H{x2} V{y2}" if ps in "lr" else f"M{x1},{y1} V{y2} H{x2}"
    d1, d2 = {"l": (-9, -5), "r": (9, -5), "t": (9, -6), "b": (9, 14)}[ps], {"l": (-9, -5), "r": (9, -5), "t": (9, -6), "b": (9, 14)}[cs]
    if len(many) > 1 and cs == "l":
        d2 = (-16, -5)
    label = (f'<text x="{x1 + d1[0]}" y="{y1 + d1[1]}" class="card">1</text>'
             f'<text x="{x2 + d2[0]}" y="{y2 + d2[1]}" class="card">{many}</text>')
    if text:
        label += f'<text x="{(x1 + x2) // 2}" y="{(y1 + y2) // 2 - 8}" class="verb">{text}</text>'
    return f'<path d="{path}"/>{label}'


def relation_map() -> str:
    """Bütün tabloların ilişkilerini gösteren SVG haritası."""
    satellites = ("addresses", "verification_codes", "user_verifications", "identity_applications", "quota_uses", "notifications",
                  "user_badges", "reports", "audit_logs")
    edges = [_edge("users", "l", name, "r", bend=230) for name in satellites]
    # Dokuz çizgi ortak bir gövdeyi paylaşır, "1" bir kez basılır (sonraki kopyalar birebir üst üste biner ve elenir).
    edges += [
        _edge("users", "r", "listings", "l", text="açar"),
        _edge("categories", "b", "listings", "t"),
        _edge("listings", "r", "requests", "l", text="alır"),
        _edge("tags", "l", "listing_tags", "r"),
        _edge("requests", "r", "handovers", "l", "0..1", bend=1025),
        _edge("requests", "r", "meetings", "l", "0..1", bend=1025),
        _edge("requests", "r", "messages", "l", bend=1025),
        _edge("requests", "r", "ratings", "l", "0..2", bend=1025),
    ]
    # Diğer kutuların etrafından dolaşan özel yollar
    ul = BOXES["users"]
    edges.append(f'<path d="M{ul[0] + 75},{ul[1] + BOX_H} V360 H905 V{BOXES["requests"][1] + BOX_H}"/>'
                 f'<text x="{ul[0] + 88}" y="{ul[1] + BOX_H + 15}" class="card">1</text>'
                 f'<text x="918" y="296" class="card">N</text><text x="635" y="352" class="verb">talep eder</text>')
    edges.append('<path d="M680,240 V130 H770 V50 H830"/><text x="690" y="233" class="card">1</text><text x="819" y="45" class="card">N</text>')
    edges.append('<path d="M1000,160 H1012 V205 H1155 V240"/><text x="1007" y="155" class="card">1</text><text x="1166" y="234" class="card">N</text>')
    boxes = "".join(
        f'<g><rect x="{x}" y="{y}" width="{BOX_W}" height="{BOX_H}" rx="4" class="{"core" if n in ("users", "listings", "requests") else ""}"/>'
        f'<text x="{x + BOX_W // 2}" y="{y + 25}" class="name">{n}</text></g>' for n, (x, y) in BOXES.items())
    lines = list(dict.fromkeys(re.findall(r"<(?:path|text)[^>]*(?:/>|>[^<]*</text>)", "".join(edges))))
    return f'<svg viewBox="0 10 1250 500">{"".join(lines)}{boxes}<text x="365" y="507" class="verb">bağımsız: teslim tetikleyicisi okur</text></svg>'


STYLE = """
@page { size: A4 landscape; margin: 11mm 12mm }
* { box-sizing: border-box } body { font: 10px/1.35 'Segoe UI', Arial, sans-serif; color: #111; margin: 0 }
h1 { font-size: 22px; margin: 0 0 2px } h2 { font-size: 15px; margin: 0 0 8px; padding: 0 0 4px; border-bottom: 2px solid #111; break-after: avoid }
.group:first-of-type { break-before: page } .pair { display: flex; gap: 8mm; align-items: flex-start; break-inside: avoid } .pair .tbl { flex: 1 } .tbl table.few { width: auto; min-width: 55% } .pair .tbl table.few { width: 100% } .lead { font-size: 11.5px; margin: 0 0 8px; max-width: 235mm }
h3 { font-size: 12px; margin: 0 0 4px; display: flex; gap: 10px; align-items: baseline; break-after: avoid }
h3 code { font: 700 13px Consolas, monospace } h3 span { color: #333; font-weight: 400 } h3 i { margin-left: auto; font: 400 10px 'Segoe UI'; color: #555 }
.tbl { margin: 0 0 10px; break-inside: avoid } .tbl p { margin: 4px 0 0; font-size: 10.5px; padding-left: 8px; border-left: 3px solid #111 }
table { border-collapse: collapse; width: 100% } th, td { border: 1px solid #777; padding: 1.3px 5px; text-align: left; vertical-align: top; overflow-wrap: anywhere }
td { font-family: Consolas, monospace; font-size: 9.6px } thead th { background: #e6e6e6; font-weight: 700; white-space: nowrap }
th small { display: block; font-weight: 400; font-size: 8px; color: #333 } .null { color: #888; font-style: italic }
.k { font-size: 7.5px; padding: 0 3px; margin-right: 3px; border: 1px solid #111; border-radius: 2px } .pk { background: #111; color: #fff } .fk { background: #fff } .uk { background: #ccc }
th em { display: block; font: italic 400 8.5px 'Segoe UI'; white-space: normal; color: #222 } .part { font-size: 9px; color: #444; margin: 6px 0 2px }
svg { width: 100%; height: auto; display: block } svg path { fill: none; stroke: #333; stroke-width: 1.3 } svg rect { fill: #fff; stroke: #111; stroke-width: 1.4 } svg rect.core { fill: #dcdcdc; stroke-width: 2.4 }
svg .name { font: 700 13.5px Consolas, monospace; text-anchor: middle } svg .card { font: 700 12px 'Segoe UI'; text-anchor: middle } svg .verb { font: italic 12px 'Segoe UI'; text-anchor: middle }
.legend { font-size: 10.5px; margin: 6px 0 0 } ol { margin: 6px 0 0; padding-left: 18px; font-size: 11px; columns: 2; column-gap: 24px }
"""

STORY = (
    "Ayşe (users 2) 3 adetlik mont ilanı açar (listings 1), iki renk etiketi ekler; yönetici onaylar.",
    "Mehmet (users 3) 1 mont ister (requests 1), Ayşe onaylar: stok 3'ten 2'ye iner, QR/PIN oluşur (handovers).",
    "Güvenli noktada buluşurlar (meetings), Ayşe QR'ı okutur: talep DELIVERED, Ayşe +10 puan.",
    "İkisi de birbirini puanlar (ratings), Ayşe İlk Adım rozetini alır (user_badges).",
    "Dernek (users 4) 20 erzak kolisi verir (listings 4); Ayşe'nin 3 kolisi onaylı bekler (requests 2).",
    "Mehmet 2 koli için gelmez (requests 3, NO_SHOW): talep iptal, 2 koli stoğa döner, dernek şikâyet eder (reports).",
    "Mehmet'in dizüstü ihtiyacına (listings 3, NEED) Ayşe destek teklif eder (requests 4, PENDING): burada veren Ayşe'dir.",
)


def render(conn) -> str:
    """Bütün sayfanın HTML'ini üretir: başlık, ilişki haritası, hikâye ve gruplar halinde tablolar."""
    story = "".join(f"<li>{html.escape(line)}</li>" for line in STORY)
    parts = [f'<h1>Destekol veritabanı: 21 tablo, örnek değerlerle</h1>'
             '<p class="lead">Kayıtlar uygulama gerçekten çalıştırılarak oluştu; kişiler hayalîdir, numaralar tablolar arasında birbirini tutar. Saatler UTC.</p>'
             + relation_map() +
             '<p class="legend"><b class="k pk">PK</b> birincil anahtar &nbsp; <b class="k fk">FK</b> yabancı anahtar &nbsp; '
             '<b class="k uk">UK</b> benzersiz &nbsp; <b>1 / N</b> ilişki sayısı &nbsp; <span class="null">NULL</span> boş değer. '
             'Şemada yalnız ana ilişkiler var; tüm FK\'ler tablo başlıklarında.</p>'
             f"<h2 style='margin-top:9px'>Örnek hikâye</h2><ol>{story}</ol>"]
    for title, tables in GROUPS:
        pieces = [draw(Table(conn, name, where), purpose, note) for name, purpose, note, where in tables]
        names = [name for name, *_ in tables]
        for left, right in PAIRS:
            if left in names:
                at = names.index(left)
                assert names[at + 1] == right
                pieces[at:at + 2] = [f'<div class="pair">{pieces[at]}{pieces[at + 1]}</div>']
                names[at:at + 2] = [left]
        # Grup başlığı ilk tabloyla aynı sayfada kalsın.
        pieces[0] = f'<div style="break-inside: avoid"><h2>{title}</h2>{pieces[0]}</div>'
        drawn = "".join(pieces)
        parts.append(f'<div class="group">{drawn}</div>')
    return f'<!doctype html><html lang="tr"><meta charset="utf-8"><title>Destekol tabloları</title><style>{STYLE}</style><body>{"".join(parts)}</body></html>'


def main() -> None:
    """Geçici veritabanında hikâyeyi oynatır, şemanın tam kapsandığını ve tutarlılık görünümlerinin boş olduğunu doğrular, HTML'i yazar."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        os.environ |= {"APP_ENV": "local", "DATABASE_PATH": str(Path(folder) / "draw.db"), "UPLOAD_DIR": folder,
                       "SECRET_KEY": "x" * 40, "IDENTITY_PEPPER": "x" * 40}
        build_story()
        from api.core.database import connect
        conn = connect(Path(folder) / "draw.db")
        every = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")} - {"schema_migrations"}
        drawn = {name for _, tables in GROUPS for name, *_ in tables}
        assert every == drawn == set(BOXES), every ^ drawn
        for check in ("v_stock_drift", "v_counter_drift"):
            assert not conn.execute(f"SELECT * FROM {check}").fetchall()
        OUTPUT.write_text(render(conn), encoding="utf-8", newline="\n")
        conn.close()
    print(OUTPUT)


if __name__ == "__main__":
    main()
