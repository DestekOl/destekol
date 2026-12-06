"""Rozet testleri: kullanıcıya söylenen eşiklerde verilir, erken verilmez, bir kez duyurulur.

Rozetler kullanıcıyı tekrar bağış yapmaya teşvik eden ödül sistemidir (api/config/catalog.py, BADGES). Ödül ancak
söz verildiği anda gelirse güven oluşturur: "5 bağış" diyen rozet 4. bağışta gelmemeli, 5.'de mutlaka gelmeli.
Mevcut testler İlk Adım ve Öğrenci rozetini sınıyor; bu dosya sayıya, kategoriye ve puana bağlı rozetleri sınar.
"""
from __future__ import annotations


def badge_codes(world, person) -> set[str]:
    """Kişinin herkese açık profilinde görünen rozet kodları."""
    return {b["code"] for b in person.get(f"/users/{person.id}/profile")["badges"]}


def give(world, giver, listing, quantity: int = 1):
    """Yeni bir alıcı bu ilana talep gönderir, veren onaylar ve QR ile teslim eder. Alıcıyı ve talep id'sini döndürür.

    Her teslim için yeni alıcı kullanılır: bir kişinin aynı ilanda tek açık talebi olabilir ve haftalık hakkı sınırlıdır.
    """
    receiver = world.person("Mehmet")
    request_id = world.approved(giver, receiver, listing, quantity)
    world.deliver(giver, receiver, request_id)
    return receiver, request_id


def test_count_badges_arrive_exactly_at_their_threshold(world):
    """İlk Adım 1., Kitap Kurdu 3. kitap tesliminde, Gönüllü 5. teslimde gelir; bir eksikte gelmez."""
    giver = world.person("Ayşe")
    books = world.listing(giver, category="BOOK", title="Ders kitapları", quantity=5)
    seen = []
    for _ in range(5):
        give(world, giver, books)
        seen.append(badge_codes(world, giver))
    assert "FIRST_STEP" in seen[0]
    assert "BOOKWORM" not in seen[1] and "BOOKWORM" in seen[2]
    assert "VOLUNTEER" not in seen[3] and "VOLUNTEER" in seen[4]
    assert "AMBASSADOR" not in seen[4]  # 15 teslim ister


def test_category_badge_counts_only_its_category(world):
    """Kitap Kurdu yalnız kitap teslimlerini sayar: 3 giysi teslimi bu rozeti vermez."""
    giver = world.person("Ayşe")
    coats = world.listing(giver, category="TEXTILE", title="Kışlık mont", quantity=3)
    for _ in range(3):
        give(world, giver, coats)
    codes = badge_codes(world, giver)
    assert "FIRST_STEP" in codes and "BOOKWORM" not in codes


def test_badges_count_deliveries_not_units(world):
    """Tek seferde 3 bilgisayar vermek 3 teslim sayılmaz: Teknoloji Köprüsü 3 ayrı teslim ister (given_total kuralı)."""
    giver = world.person("Ayşe")
    laptops = world.listing(giver, category="TECH", title="Dizüstü bilgisayar", quantity=3)
    give(world, giver, laptops, quantity=3)
    assert giver.get("/auth/me")["given_count"] == 3          # sayaç adet sayar
    assert "TECH_BRIDGE" not in badge_codes(world, giver)    # rozet teslim sayar


def test_trusted_needs_three_ratings_averaging_four_and_a_half(world):
    """Güvenilir rozeti en az 3 değerlendirme ve 4.5 ortalama ister; 2 değerlendirmede gelmez."""
    giver = world.person("Ayşe")
    books = world.listing(giver, category="BOOK", quantity=3)
    for n in range(3):
        receiver, request_id = give(world, giver, books)
        receiver.post(f"/requests/{request_id}/ratings", {"score": 5}, 201)
        if n == 1:
            assert "TRUSTED" not in badge_codes(world, giver)
    assert "TRUSTED" in badge_codes(world, giver)


def test_low_average_keeps_trusted_away(world):
    """Üç değerlendirmenin ortalaması 4.5'in altındaysa (5, 5, 3 = 4.33) rozet verilmez."""
    giver = world.person("Ayşe")
    books = world.listing(giver, category="BOOK", quantity=3)
    for score in (5, 5, 3):
        receiver, request_id = give(world, giver, books)
        receiver.post(f"/requests/{request_id}/ratings", {"score": score}, 201)
    assert "TRUSTED" not in badge_codes(world, giver)


def test_receiving_does_not_earn_giving_badges(world):
    """Rozetler veren içindir: üç kez teslim ALAN kişi İlk Adım rozeti almaz."""
    receiver = world.person("Mehmet")
    for n in range(3):
        giver = world.person("Ayşe")
        request_id = world.approved(giver, receiver, world.listing(giver, title=f"Kitap {n}"))
        world.deliver(giver, receiver, request_id)
    assert receiver.get("/auth/me")["received_count"] == 3
    assert "FIRST_STEP" not in badge_codes(world, receiver)


def test_each_badge_is_announced_once(world):
    """Rozet kazanılınca bildirim gelir; sonraki teslimler aynı rozeti tekrar duyurmaz."""
    giver = world.person("Ayşe")
    books = world.listing(giver, quantity=2)
    give(world, giver, books)
    give(world, giver, books)
    awarded = [n for n in giver.get("/notifications") if n["kind"] == "badge.awarded"]
    assert [n["title"] for n in awarded] == ["Yeni rozet: İlk Adım"]
    assert awarded[0]["target_type"] == "profile" and awarded[0]["target_id"] == giver.id
