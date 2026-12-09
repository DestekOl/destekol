"""Varlık-ilişki (E/R) diyagramını Chen gösterimiyle SVG olarak çizer. tools/draw_tables.py belgenin başına koyar.

Gösterim: dikdörtgen varlık, oval nitelik, eşkenar dörtgen ilişki. Altı çizili nitelik birincil anahtardır,
kesikli altı çizili zayıf varlığın kısmi anahtarıdır, kesikli oval türetilmiş niteliktir (değerini trigger hesaplar).
Çift dikdörtgen zayıf varlık, çift eşkenar dörtgen onu tanımlayan ilişkidir. Yabancı anahtarlar nitelik olarak
çizilmez, Chen gösteriminde onları ilişkiler temsil eder. Nitelikler veritabanının kendisinden okunur.
"""
from __future__ import annotations

import html
import math
from dataclasses import dataclass, field

# Varlık kutusu ve ilişki yüksekliği, nitelik ovalinin yüksekliği (piksel).
ENTITY_H, DIAMOND_H, OVAL_H = 40, 50, 24
# Yazı genişliği tahmini için harf başına piksel (11 ve 13 px Segoe UI).
CHAR_SMALL, CHAR_BIG = 6.1, 7.6
# Bir yay dolunca nitelikler bir sonraki, bu kadar dışarıdaki yaya geçer.
RING_STEP = 34

# Değerini trigger hesaplayan (türetilmiş) nitelikler.
DERIVED = {("users", "given_count"), ("users", "received_count"), ("users", "points"), ("listings", "remaining_quantity")}
# Zayıf varlıklar ve kısmi anahtarları (sahibinin anahtarıyla birlikte satırı tanımlar).
WEAK = {"user_verifications": "channel", "user_badges": "code", "handovers": None}


@dataclass(frozen=True)
class Rel:
    """Bir ilişki: ad, iki uçtaki varlık ve kardinalite, temsil ettiği yabancı anahtar sütunları."""

    name: str
    left: str
    left_card: str
    right: str
    right_card: str
    columns: tuple[str, ...]
    identifying: bool = False


RELATIONS = (
    Rel("SAHİPTİR", "users", "1", "addresses", "N", ("addresses.user_id",)),
    Rel("ALIR", "users", "1", "verification_codes", "N", ("verification_codes.user_id",)),
    Rel("KANITLAR", "users", "1", "user_verifications", "N", ("user_verifications.user_id",), True),
    Rel("BAŞVURUR", "users", "1", "identity_applications", "N", ("identity_applications.user_id",)),
    Rel("İNCELER", "users", "1", "identity_applications", "N", ("identity_applications.reviewed_by",)),
    Rel("HARCAR", "users", "1", "quota_uses", "N", ("quota_uses.user_id",)),
    Rel("KAZANIR", "users", "1", "user_badges", "N", ("user_badges.user_id",), True),
    Rel("BİLDİRİLİR", "users", "1", "notifications", "N", ("notifications.user_id",)),
    Rel("YAPAR", "users", "1", "audit_logs", "N", ("audit_logs.actor_id",)),
    Rel("ŞİKÂYET EDER", "users", "1", "reports", "N", ("reports.reporter_id",)),
    Rel("HAKKINDADIR", "users", "1", "reports", "N", ("reports.subject_user_id",)),
    Rel("SONUÇLANDIRIR", "users", "1", "reports", "N", ("reports.resolved_by",)),
    Rel("AÇAR", "users", "1", "listings", "N", ("listings.owner_id",)),
    Rel("ONAYLAR", "users", "1", "listings", "N", ("listings.reviewed_by",)),
    Rel("SINIFLANDIRIR", "categories", "1", "listings", "N", ("listings.category_id",)),
    Rel("KONUMUDUR", "addresses", "1", "listings", "N", ("listings.address_id",)),
    Rel("ETİKETLENİR", "listings", "M", "tags", "N", ("listing_tags.listing_id", "listing_tags.tag_id")),
    Rel("İSTENİR", "listings", "1", "requests", "N", ("requests.listing_id",)),
    Rel("TALEP EDER", "users", "1", "requests", "N", ("requests.requester_id",)),
    Rel("İPTAL EDER", "users", "1", "requests", "N", ("requests.cancelled_by",)),
    Rel("KODUDUR", "requests", "1", "handovers", "1", ("handovers.request_id",), True),
    Rel("PLANLANIR", "requests", "1", "meetings", "1", ("meetings.request_id",)),
    Rel("AĞIRLAR", "safe_points", "1", "meetings", "N", ("meetings.safe_point_id",)),
    Rel("BELİRLER", "users", "1", "meetings", "N", ("meetings.set_by",)),
    Rel("GELMEDİ", "users", "1", "meetings", "N", ("meetings.absent_user_id",)),
    Rel("İÇERİR", "requests", "1", "messages", "N", ("messages.request_id",)),
    Rel("GÖNDERİR", "users", "1", "messages", "N", ("messages.sender_id",)),
    Rel("DEĞERLENDİRİLİR", "requests", "1", "ratings", "N", ("ratings.request_id",)),
    Rel("PUANLAR", "users", "1", "ratings", "N", ("ratings.rater_id",)),
    Rel("PUANLANIR", "users", "1", "ratings", "N", ("ratings.ratee_id",)),
)


@dataclass
class Page:
    """Bir diyagram sayfası: varlık konumları, ilişki konumları ve hangi varlıkların nitelikleriyle çizileceği.

    attrs: varlık -> (başlangıç açısı, bitiş açısı) derece; 0 sağ, 90 aşağı. Nitelikler bu yay boyunca dizilir.
    relations: ilişki adı ve uçları -> eşkenar dörtgenin konumu. Aynı adlı iki ilişki uçlarıyla ayırt edilir.
    """

    title: str
    lead: str
    size: tuple[int, int]
    entities: dict[str, tuple[int, int]]
    relations: dict[tuple[str, str, str], tuple[int, int]]
    attrs: dict[str, tuple[float, float]] = field(default_factory=dict)
    radius: dict[str, int] = field(default_factory=dict)
    notes: tuple[tuple[int, int, str], ...] = ()
    sizes: dict[str, tuple[int, int]] = field(default_factory=dict)


def _rel(name: str, left: str, right: str) -> Rel:
    """Ada ve uçlara göre ilişkiyi bulur."""
    return next(r for r in RELATIONS if (r.name, r.left, r.right) == (name, left, right))


PAGES = (
    Page("Genel bakış", "Bütün varlıklar ve ana ilişkiler. Nitelikler ve kişiye ikinci kez bağlanan ilişkiler (onaylayan, "
         "iptal eden, puanlanan...) sonraki sayfalarda.",
         (1600, 980),
         {"users": (560, 480), "addresses": (110, 60), "verification_codes": (110, 165), "user_verifications": (110, 270),
          "identity_applications": (110, 375), "quota_uses": (110, 480), "user_badges": (110, 585),
          "notifications": (110, 690), "audit_logs": (110, 795), "reports": (110, 900),
          "categories": (900, 70), "listings": (900, 300), "tags": (1340, 300),
          "requests": (900, 690), "handovers": (1290, 560), "meetings": (1260, 690), "safe_points": (1540, 690),
          "messages": (1290, 820), "ratings": (1250, 930), "point_rules": (790, 880)},
         {("SAHİPTİR", "users", "addresses"): (330, 60), ("ALIR", "users", "verification_codes"): (330, 165),
          ("KANITLAR", "users", "user_verifications"): (330, 270),
          ("BAŞVURUR", "users", "identity_applications"): (330, 375), ("HARCAR", "users", "quota_uses"): (330, 480),
          ("KAZANIR", "users", "user_badges"): (330, 585), ("BİLDİRİLİR", "users", "notifications"): (330, 690),
          ("YAPAR", "users", "audit_logs"): (330, 795), ("ŞİKÂYET EDER", "users", "reports"): (330, 900),
          ("AÇAR", "users", "listings"): (730, 300), ("SINIFLANDIRIR", "categories", "listings"): (900, 185),
          ("ETİKETLENİR", "listings", "tags"): (1120, 300), ("İSTENİR", "listings", "requests"): (900, 500),
          ("TALEP EDER", "users", "requests"): (730, 690), ("KODUDUR", "requests", "handovers"): (1090, 560),
          ("PLANLANIR", "requests", "meetings"): (1090, 690), ("AĞIRLAR", "safe_points", "meetings"): (1405, 690),
          ("İÇERİR", "requests", "messages"): (1090, 820), ("DEĞERLENDİRİLİR", "requests", "ratings"): (1000, 930)},
         notes=((790, 925, "bağımsız: teslim trigger'ı puan katsayısını okur"),), sizes={"users": (110, 900)}),
    Page("Kullanıcı ve hesap", "Hesap, adres, doğrulama ve kimlik başvurusu. Kişi bir talepte veren, diğerinde alan "
         "olabildiği için ayrı bağışçı / ihtiyaç sahibi varlığı yoktur.",
         (1600, 1000),
         {"users": (800, 330), "addresses": (230, 700), "verification_codes": (520, 820),
          "user_verifications": (860, 840), "identity_applications": (1290, 800), "quota_uses": (240, 330),
          "user_badges": (1400, 330)},
         {("SAHİPTİR", "users", "addresses"): (400, 560), ("ALIR", "users", "verification_codes"): (640, 600),
          ("KANITLAR", "users", "user_verifications"): (860, 600), ("BAŞVURUR", "users", "identity_applications"): (1060, 560),
          ("İNCELER", "users", "identity_applications"): (1240, 560), ("HARCAR", "users", "quota_uses"): (500, 330),
          ("KAZANIR", "users", "user_badges"): (1120, 330)},
         {"users": (195, 345), "addresses": (100, 290), "verification_codes": (25, 155), "user_verifications": (35, 145),
          "identity_applications": (-20, 160), "quota_uses": (195, 345), "user_badges": (-60, 60)},
         {"users": 130, "identity_applications": 110}),
    Page("İlan", "İlanın tek kategorisi, seçilen adresi ve çok değerli özellikleri. Etiketler M:N ilişkiyle bağlanır "
         "(listing_tags tablosu bu ilişkinin kendisidir).",
         (1600, 1000),
         {"listings": (800, 500), "users": (150, 420), "addresses": (150, 640), "categories": (1450, 330),
          "tags": (1450, 670)},
         {("AÇAR", "users", "listings"): (420, 360), ("ONAYLAR", "users", "listings"): (420, 470),
          ("KONUMUDUR", "addresses", "listings"): (420, 600),
          ("SINIFLANDIRIR", "categories", "listings"): (1170, 420), ("ETİKETLENİR", "listings", "tags"): (1170, 590)},
         {"listings": ((198, 342), (20, 162)), "categories": (-100, 80), "tags": (-20, 120)},
         {"listings": 40}),
    Page("Talep ve teslim", "Talep bir ilana yapılır. Onaylanınca tek kullanımlık teslim kodu oluşur, bir güvenli noktada "
         "buluşulur.",
         (1600, 1000),
         {"requests": (640, 470), "users": (150, 470), "listings": (300, 150), "handovers": (1060, 300),
          "meetings": (1000, 700), "safe_points": (1400, 700)},
         {("TALEP EDER", "users", "requests"): (390, 410), ("İPTAL EDER", "users", "requests"): (390, 520),
          ("İSTENİR", "listings", "requests"): (470, 300), ("KODUDUR", "requests", "handovers"): (850, 370),
          ("PLANLANIR", "requests", "meetings"): (830, 600), ("AĞIRLAR", "safe_points", "meetings"): (1210, 700),
          ("BELİRLER", "users", "meetings"): (560, 660), ("GELMEDİ", "users", "meetings"): (560, 820)},
         {"requests": (240, 330), "handovers": (-80, 80), "meetings": (15, 130), "safe_points": (-90, 90)},
         {"requests": 45}),
    Page("Mesaj ve puan", "Mesajı ve puanı yalnız talebin iki tarafı verebilir; puan teslimden sonra açılır.",
         (1600, 900),
         {"requests": (800, 160), "users": (800, 600), "messages": (330, 400), "ratings": (1270, 400)},
         {("İÇERİR", "requests", "messages"): (520, 230), ("GÖNDERİR", "users", "messages"): (520, 560),
          ("DEĞERLENDİRİLİR", "requests", "ratings"): (1070, 230), ("PUANLAR", "users", "ratings"): (1010, 560),
          ("PUANLANIR", "users", "ratings"): (1180, 680)},
         {"messages": (260, 100), "ratings": (-80, 80)}),
    Page("Şikâyet, bildirim ve denetim", "Şikâyet bir kişiye ya da ilana yapılır; denetim kaydı yalnız eklenir, "
         "değiştirilemez.",
         (1600, 900),
         {"users": (800, 450), "reports": (1300, 450), "notifications": (300, 200), "audit_logs": (300, 700),
          "point_rules": (800, 820), "quota_limits": (1300, 780), "quota_identity_bonus": (1300, 130)},
         {("ŞİKÂYET EDER", "users", "reports"): (1040, 330), ("HAKKINDADIR", "users", "reports"): (1040, 450),
          ("SONUÇLANDIRIR", "users", "reports"): (1040, 570), ("BİLDİRİLİR", "users", "notifications"): (560, 300),
          ("YAPAR", "users", "audit_logs"): (560, 600)},
         {"reports": (-90, 90), "notifications": (100, 300), "audit_logs": (60, 260), "point_rules": (200, 340),
          "quota_limits": (200, 340), "quota_identity_bonus": (20, 160)},
         {"reports": 130},
         notes=((800, 880, "bağımsız varlık: teslim trigger'ı katsayıyı buradan okur"),
                (1300, 880, "bağımsız varlık: haftalık kota limitleri (yönetici ayarlı)"),
                (1300, 40, "bağımsız varlık: kimlik onayı bonusu"))),
)


def text_width(text: str, big: bool = False) -> float:
    """Yazının yaklaşık genişliği."""
    return len(text) * (CHAR_BIG if big else CHAR_SMALL)


def entity_size(name: str, sizes: dict[str, tuple[int, int]] | None = None) -> tuple[float, float]:
    """Varlık kutusunun genişliği ve yüksekliği. Sayfa, çok ilişkisi olan varlığı uzun çizebilir (çizgiler ayrı yerden bağlansın)."""
    if sizes and name in sizes:
        return sizes[name]
    return text_width(name, True) + 34, ENTITY_H


def diamond_size(name: str) -> tuple[float, float]:
    """İlişki eşkenar dörtgeninin genişliği ve yüksekliği."""
    return text_width(name) + 58, DIAMOND_H


def border_point(center: tuple[float, float], size: tuple[float, float], toward: tuple[float, float],
                 diamond: bool = False) -> tuple[float, float]:
    """Merkezden hedefe giden doğrunun şeklin kenarını kestiği nokta (çizgi şeklin içine girmesin)."""
    (cx, cy), (w, h) = center, size
    dx, dy = toward[0] - cx, toward[1] - cy
    if dx == dy == 0:
        return center
    if diamond:
        scale = 1 / (abs(dx) / (w / 2) + abs(dy) / (h / 2))
    else:
        scale = min((w / 2) / abs(dx) if dx else math.inf, (h / 2) / abs(dy) if dy else math.inf)
    return cx + dx * scale, cy + dy * scale


@dataclass
class Box:
    """Çakışma denetimi için bir şeklin sınır kutusu."""

    label: str
    x0: float
    y0: float
    x1: float
    y1: float

    def hits(self, other: "Box") -> bool:
        """İki kutu üst üste biniyor mu?"""
        return self.x0 < other.x1 and other.x0 < self.x1 and self.y0 < other.y1 and other.y0 < self.y1


class Canvas:
    """SVG parçalarını ve çakışma denetimi için kutuları toplar."""

    def __init__(self) -> None:
        """Boş çizim."""
        self.lines: list[str] = []
        self.shapes: list[str] = []
        self.boxes: list[Box] = []
        # İlişki çizgilerinin üstünden geçen küçük kutular: nitelik ovali bir çizginin üstüne konmasın.
        self.wires: list[Box] = []
        self.sizes: dict[str, tuple[int, int]] = {}
        self.problems: list[str] = []

    def wire(self, a: tuple[float, float], b: tuple[float, float]) -> None:
        """İlişki çizgisini çakışma denetimine ekler."""
        steps = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 8))
        for i in range(steps + 1):
            x, y = a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps
            self.wires.append(Box("wire", x - 2, y - 2, x + 2, y + 2))

    def box(self, label: str, cx: float, cy: float, w: float, h: float) -> None:
        """Şeklin sınır kutusunu kaydeder."""
        self.boxes.append(Box(label, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))

    def line(self, a: tuple[float, float], b: tuple[float, float], double: bool = False) -> None:
        """İki nokta arasında çizgi. Çift çizgi zayıf varlığın tam katılımını gösterir."""
        if double:
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy) or 1
            ox, oy = -dy / length * 2.2, dx / length * 2.2
            for sign in (1, -1):
                self.lines.append(f'<line x1="{a[0] + sign * ox:.1f}" y1="{a[1] + sign * oy:.1f}" '
                                  f'x2="{b[0] + sign * ox:.1f}" y2="{b[1] + sign * oy:.1f}"/>')
        else:
            self.lines.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')

    def entity(self, name: str, at: tuple[float, float], reference: bool) -> None:
        """Varlık dikdörtgeni; zayıf varlık çift çizgili. Nitelikleri başka sayfada olan varlık gri çizilir."""
        w, h = entity_size(name, self.sizes)
        x, y = at[0] - w / 2, at[1] - h / 2
        css = "ent ref" if reference else "ent"
        self.shapes.append(f'<rect class="{css}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}"/>')
        if name in WEAK:
            self.shapes.append(f'<rect class="inner" x="{x + 4:.1f}" y="{y + 4:.1f}" width="{w - 8:.1f}" height="{h - 8}"/>')
        self.shapes.append(f'<text class="en" x="{at[0]:.1f}" y="{at[1] + 5:.1f}">{name}</text>')
        self.box(name, at[0], at[1], w, h)

    def diamond(self, rel: Rel, at: tuple[float, float]) -> None:
        """İlişki eşkenar dörtgeni; tanımlayıcı ilişki çift çizgili."""
        w, h = diamond_size(rel.name)
        x, y = at

        def points(inset: float) -> str:
            return (f"{x - w / 2 + inset * 2:.1f},{y:.1f} {x:.1f},{y - h / 2 + inset:.1f} "
                    f"{x + w / 2 - inset * 2:.1f},{y:.1f} {x:.1f},{y + h / 2 - inset:.1f}")

        self.shapes.append(f'<polygon class="rel" points="{points(0)}"/>')
        if rel.identifying:
            self.shapes.append(f'<polygon class="inner" points="{points(5)}"/>')
        self.shapes.append(f'<text class="rn" x="{x:.1f}" y="{y + 4:.1f}">{html.escape(rel.name)}</text>')
        self.box(rel.name, x, y, w * 0.8, h * 0.8)

    def card(self, text: str, start: tuple[float, float], end: tuple[float, float]) -> None:
        """Kardinalite etiketi: çizginin varlık ucuna yakın, çizginin yanına yazılır."""
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy) or 1
        ux, uy = dx / length, dy / length
        x, y = start[0] + ux * 16 - uy * 10, start[1] + uy * 16 + ux * 10
        self.shapes.append(f'<text class="card" x="{x:.1f}" y="{y + 4:.1f}">{text}</text>')


def place_attributes(canvas: Canvas, entity: str, at: tuple[float, float], columns: list[tuple[str, bool]],
                     sector: tuple[float, float], base: int, size: tuple[int, int]) -> None:
    """Nitelik ovallerini varlığın çevresinde tek bir elips yayına sırayla dizer: çizgiler birbirini kesmez.

    Yarıçap, ovaller birbirine, başka şekillere ve ilişki çizgilerine değmeyene kadar büyütülür."""
    start, end = math.radians(sector[0]), math.radians(sector[1])
    ew, eh = entity_size(entity, canvas.sizes)
    widths = [text_width(name) + 22 for name, _ in columns]

    def boxes_on(radius: float, shift: int) -> tuple[list[Box], int]:
        """Elips yayı boyunca ovalleri sırayla, bir öncekine değmeyen ilk noktaya koyar. Kullanılmayan nokta sayısını da döner."""
        samples = [start + (end - start) * k / 600 for k in range(601)]
        points = [(at[0] + math.cos(t) * (radius * 1.5 + ew / 2), at[1] + math.sin(t) * (radius + eh / 2)) for t in samples]
        spots, k = [], shift
        for (name, _), w in zip(columns, widths):
            while k < len(points):
                x, y = points[k]
                box = Box(name, x - w / 2 - 4, y - OVAL_H / 2 - 3, x + w / 2 + 4, y + OVAL_H / 2 + 3)
                if not spots or not box.hits(spots[-1]):
                    spots.append(box)
                    break
                k += 1
            else:
                return [], 0
        return spots, len(points) - 1 - k

    best: tuple[int, list[Box], list[str]] | None = None
    for radius in range(base, base + 700, 4):
        spots, spare = boxes_on(radius, 0)
        if not spots:
            continue
        # Artan yer iki uca bölüştürülür ki nitelik grubu yayın ortasında dursun.
        # Kaydırılmış dizilim eğrilik yüzünden sığmazsa kaydırılmamışı kullanılır.
        spots = boxes_on(radius, spare // 2)[0] or spots
        faults = [f"{a.label}~{b.label}" for a in spots for b in canvas.boxes + canvas.wires if a.hits(b)]
        # Ovale giden çizgi de başka bir şeklin üstünden geçmemeli.
        others = [b for b in canvas.boxes if b.label != entity]
        for spot in spots:
            cx, cy = (spot.x0 + spot.x1) / 2, (spot.y0 + spot.y1) / 2
            steps = max(1, int(math.hypot(cx - at[0], cy - at[1]) / 8))
            for k in range(steps):
                x, y = at[0] + (cx - at[0]) * k / steps, at[1] + (cy - at[1]) * k / steps
                dot = Box("", x - 1, y - 1, x + 1, y + 1)
                if not dot.hits(spot) and any(dot.hits(b) for b in others):
                    faults.append(f"{spot.label} line")
                    break
        if best is None or len(faults) < best[0]:
            best = (len(faults), spots, faults)
        if not faults:
            break
    if best is None:
        raise ValueError(f"no room for the attributes of {entity}")
    _, spots, faults = best
    canvas.problems += [f"{entity}: {f}" for f in dict.fromkeys(faults)]
    for (name, primary), spot, w in zip(columns, spots, widths):
        x, y = (spot.x0 + spot.x1) / 2, (spot.y0 + spot.y1) / 2
        canvas.line(border_point(at, (ew, eh), (x, y)), border_point((x, y), (w, OVAL_H), at, diamond=True))
        dashed = (entity, name) in DERIVED
        canvas.shapes.append(f'<ellipse class="att{" der" if dashed else ""}" cx="{x:.1f}" cy="{y:.1f}" '
                             f'rx="{w / 2:.1f}" ry="{OVAL_H / 2}"/>')
        key = ' class="pk part"' if WEAK.get(entity) == name else ' class="pk"' if primary else ""
        canvas.shapes.append(f'<text class="an" x="{x:.1f}" y="{y + 4:.1f}"><tspan{key}>{name}</tspan></text>')
        canvas.box(f"{entity}.{name}", x, y, w, OVAL_H)


def draw_page(page: Page, schema: dict[str, list[tuple[str, bool]]]) -> tuple[str, list[str]]:
    """Bir sayfanın SVG'si ve bulunan çakışmalar."""
    canvas = Canvas()
    canvas.sizes = page.sizes
    for key, at in page.relations.items():
        rel = _rel(*key)
        for end, card in ((rel.left, rel.left_card), (rel.right, rel.right_card)):
            center = page.entities[end]
            # Uzun çizilen varlıkta çizgi, dörtgenin hizasından yatay girer.
            size = entity_size(end, page.sizes)
            target = (at[0], min(max(at[1], center[1] - size[1] / 2 + 12), center[1] + size[1] / 2 - 12))
            source = (center[0], target[1]) if end in page.sizes else center
            a = border_point(source, (size[0], size[1] if end not in page.sizes else 2), at) if end in page.sizes                 else border_point(center, size, at)
            b = border_point(at, diamond_size(rel.name), source, diamond=True)
            canvas.line(a, b, double=rel.identifying and end in WEAK)
            canvas.wire(a, b)
            canvas.card(card, a, b)
        canvas.diamond(rel, at)
    # Önce bütün varlıklar çizilir ki nitelikler onların üstüne düşmesin.
    for name, at in page.entities.items():
        canvas.entity(name, at, reference=bool(page.attrs) and name not in page.attrs)
    canvas.wires = [w for w in canvas.wires if not any(w.hits(b) for b in canvas.boxes)]
    for name, sectors in page.attrs.items():
        # Birden çok yay verilebilir (ilişki çizgileri araya girdiğinde); nitelikler yay uzunluğuna göre bölüştürülür.
        sectors = sectors if isinstance(sectors[0], tuple) else (sectors,)
        columns, spans = schema[name], [abs(b - a) for a, b in sectors]
        cut = [round(len(columns) * sum(spans[:i]) / sum(spans)) for i in range(len(spans) + 1)]
        for i, sector in enumerate(sectors):
            place_attributes(canvas, name, page.entities[name], columns[cut[i]:cut[i + 1]], sector,
                             page.radius.get(name, 60), page.size)
    notes = "".join(f'<text class="note" x="{x}" y="{y}">{html.escape(t)}</text>' for x, y, t in page.notes)
    clashes = [f"{a.label} / {b.label}" for i, a in enumerate(canvas.boxes) for b in canvas.boxes[i + 1:] if a.hits(b)]
    # Görünüm alanı çizilen her şeyi kapsar: nitelikler sayfa planının dışına taşsa da kesilmez.
    x0 = min(b.x0 for b in canvas.boxes) - 30
    y0 = min([b.y0 for b in canvas.boxes] + [y - 20 for _, y, _ in page.notes]) - 30
    x1 = max(b.x1 for b in canvas.boxes) + 30
    y1 = max([b.y1 for b in canvas.boxes] + [y + 10 for _, y, _ in page.notes]) + 30
    outside: list[str] = []
    svg = (f'<svg class="er" viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}">{"".join(canvas.lines)}{"".join(canvas.shapes)}{notes}</svg>')
    return svg, clashes + canvas.problems + [f"{label} outside" for label in outside]


def schema_of(conn) -> dict[str, list[tuple[str, bool]]]:
    """Her tablonun Chen niteliği olan sütunları: yabancı anahtar sütunları ilişki olarak çizildiği için çıkarılır."""
    result = {}
    for (table,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name <> 'schema_migrations'"):
        foreign = {row["from"] for row in conn.execute(f"PRAGMA foreign_key_list({table})")}
        result[table] = [(row["name"], bool(row["pk"])) for row in conn.execute(f"PRAGMA table_info({table})")
                         if row["name"] not in foreign]
    return result


def check_coverage(conn) -> None:
    """Her tablo bir varlık ya da ilişki olarak, her yabancı anahtar bir ilişki olarak en az bir sayfada çizilmiş olmalı."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")} - {"schema_migrations"}
    drawn = {name for page in PAGES for name in page.entities} | {"listing_tags"}
    assert tables == drawn, tables ^ drawn
    homes = [name for page in PAGES for name in page.attrs]
    assert sorted(homes) == sorted(tables - {"listing_tags"}), "each entity needs exactly one attribute page"
    foreign = {f"{t}.{row['from']}" for t in tables for row in conn.execute(f"PRAGMA foreign_key_list({t})")}
    used = {(r.name, r.left, r.right) for page in PAGES for r in map(lambda k: _rel(*k), page.relations)}
    covered = {c for r in RELATIONS if (r.name, r.left, r.right) in used for c in r.columns}
    assert foreign == covered, foreign ^ covered


def diagrams(conn) -> tuple[list[tuple[Page, str]], list[str]]:
    """Bütün sayfaların SVG'leri ve çakışma listesi."""
    check_coverage(conn)
    schema = schema_of(conn)
    pages, problems = [], []
    for page in PAGES:
        svg, clashes = draw_page(page, schema)
        pages.append((page, svg))
        problems += [f"{page.title}: {c}" for c in clashes]
    return pages, problems


STYLE = """
svg.er { width: 100%; height: auto; display: block }
svg.er line { stroke: #222; stroke-width: 1.3 }
svg.er rect.ent { fill: #fff; stroke: #111; stroke-width: 2 } svg.er rect.ref { fill: #ececec; stroke: #555 }
svg.er .inner { fill: none; stroke: #111; stroke-width: 1.3 }
svg.er polygon.rel { fill: #fff; stroke: #111; stroke-width: 1.6 }
svg.er ellipse.att { fill: #fff; stroke: #333; stroke-width: 1.2 } svg.er ellipse.der { stroke-dasharray: 4 3 }
svg.er text { text-anchor: middle; font-family: 'Segoe UI', Arial, sans-serif }
svg.er .en { font: 700 13px Consolas, monospace } svg.er .rn { font-size: 11px; font-weight: 600 }
svg.er .an { font-size: 11px } svg.er .pk { text-decoration: underline; font-weight: 700 }
svg.er .part { text-decoration-style: dashed } svg.er .card { font: 700 13px 'Segoe UI' }
svg.er .note { font: italic 12px 'Segoe UI'; fill: #444 }
"""

LEGEND = ("Dikdörtgen varlık, oval nitelik, eşkenar dörtgen ilişki. <u><b>Altı çizili</b></u> birincil anahtar, "
          "kesikli altı çizili zayıf varlığın kısmi anahtarı, kesikli oval türetilmiş nitelik (trigger hesaplar). "
          "Çift dikdörtgen zayıf varlık, çift eşkenar dörtgen onu tanımlayan ilişki, çift çizgi tam katılım. "
          "1, N, M kardinalitedir. Yabancı anahtarlar ilişkilerle gösterilir; gri varlığın nitelikleri başka sayfadadır.")
