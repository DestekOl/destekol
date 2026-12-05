"""Güven ve yönetim testleri: değerlendirme, profil gizliliği, şikayet, bildirim, denetim kaydı, pano ve katalog.
"""
from __future__ import annotations

from tests.conftest import code_of


def delivered(world):
    """Yardımcı: bir bağışı baştan sona teslim eder ve (veren, alan, talep id) döndürür."""
    giver, receiver = world.person("Ayşe"), world.person("Mehmet")
    request_id = world.approved(giver, receiver, world.listing(giver))
    world.deliver(giver, receiver, request_id)
    return giver, receiver, request_id


def test_rating_is_mutual_and_revealed_together(world):
    """Karşılıklı değerlendirme: karşı tarafın yorumu, siz de puanlayana kadar gizlidir. İkinci puan 409, 1-5 dışı puan 422 verir."""
    giver, receiver, request_id = delivered(world)
    url = f"/requests/{request_id}/ratings"
    receiver.post(url, {"score": 5, "comment": "Çok kibar"}, 201)
    assert giver.get(url)["theirs"] is None
    assert giver.get(f"/users/{giver.id}/profile")["recent_ratings"] == []
    assert giver.post(url, {"score": 4}, 201)["theirs"]["comment"] == "Çok kibar"
    assert giver.get(f"/users/{giver.id}/profile")["recent_ratings"][0]["rater_name"] == "Mehmet K."
    assert code_of(giver.call("POST", url, 409, json={"score": 1})) == "rating.already"
    giver.call("POST", url, 422, json={"score": 6})


def test_rating_needs_delivery_and_membership(world):
    """Teslim edilmemiş talepte puan verilemez, talebin tarafı olmayan 404 alır."""
    owner, user, stranger = world.person(), world.person(), world.person()
    request_id = world.approved(owner, user, world.listing(owner))
    url = f"/requests/{request_id}/ratings"
    assert code_of(user.call("POST", url, 409, json={"score": 5})) == "rating.not_completed"
    assert stranger.call("POST", url, json={"score": 5}).status_code == 404


def test_public_profile_hides_private_data(world):
    """Herkese açık profil e-posta, soyad ve telefon içermez. Yönetici profili görünmez."""
    giver, _, _ = delivered(world)
    text = world.client.get(f"/api/v1/users/{giver.id}/profile").text
    assert giver.email not in text and "Kaya" not in text and "phone\":\"" not in text
    assert world.client.get(f"/api/v1/users/{world.admin.id}/profile").status_code == 404


def test_admin_can_open_own_public_profile_but_not_others(world):
    """Yönetici profili başkalarına görünmez ama hesabın sahibi kendi herkese açık profilini görebilir (Q19)."""
    url = f"/users/{world.admin.id}/profile"
    assert world.admin.call("GET", url).status_code == 200
    assert world.person().call("GET", url).status_code == 404
    assert world.client.get(f"/api/v1{url}").status_code == 404


def test_reports_are_deduplicated_flagged_and_resolved(world):
    """Şikayetler: aynı hedefe ikinci açık şikayet ve kendini şikayet reddedilir, çok kişiden şikayet alan kuyruğun üstüne çıkar, yönetici çözer ve kapanmış şikayet tekrar çözülemez."""
    target = world.person("Hedef")
    listing = world.listing(target)
    quiet = world.person()
    world.person().post("/reports", {"target_type": "USER", "target_id": quiet.id, "reason": "SPAM"}, 201)
    body = {"target_type": "LISTING", "target_id": listing["id"], "reason": "FRAUD"}
    reporters = [world.person() for _ in range(world.settings.report_flag_threshold)]
    for person in reporters:
        person.post("/reports", body, 201)
    world.person().post("/reports", {"target_type": "USER", "target_id": quiet.id, "reason": "OTHER"}, 201)
    assert code_of(reporters[0].call("POST", "/reports", 409, json=body)) == "report.duplicate"
    assert code_of(target.call("POST", "/reports", 409, json=body)) == "report.self"
    queue = world.admin.get("/admin/reports", params={"status": "OPEN"})
    assert queue[0]["subject_user_id"] == target.id and queue[0]["subject_open_reports"] == 3
    url = f"/admin/reports/{queue[0]['id']}/resolve"
    assert world.admin.post(url, {"status": "RESOLVED", "note": "Uyarıldı"})["status"] == "RESOLVED"
    assert code_of(world.admin.call("POST", url, 409, json={"status": "RESOLVED", "note": "x!"})) == "report.closed"


def test_notifications_belong_to_their_owner(world):
    """Bildirimi yalnız sahibi okundu yapabilir, hepsini okundu yapınca sayaç sıfırlanır."""
    user, other = world.person(), world.person()
    first = user.get("/notifications")[0]["id"]
    assert other.call("POST", f"/notifications/{first}/read").status_code == 404
    user.post(f"/notifications/{first}/read", expect=204)
    user.post("/notifications/read-all", expect=204)
    assert user.get("/notifications/unread-count")["count"] == 0


def test_audit_records_actor_and_address(world):
    """Denetim kaydı işlemi yapan kişiyi, ayrıntıyı ve IP adresini taşır."""
    giver, _, request_id = delivered(world)
    rows = world.admin.get("/admin/audit", params={"action": "request.delivered"})
    assert rows[0]["actor_id"] == giver.id and rows[0]["detail"]["request_id"] == request_id
    assert rows[0]["ip_address"] == "testclient"


def test_overview_and_user_search(world):
    """Yönetici panosu doğru sayıları verir, kullanıcı araması büyük küçük harfe bakmaz, yönetici hesabı askıya alınamaz."""
    delivered(world)
    overview = world.admin.get("/admin/overview")
    assert overview["requests"] == {"DELIVERED": 1} and overview["delivered_by_category"] == {"BOOK": 1}
    assert len(world.admin.get("/admin/users", params={"q": "MEHMET"})) == 1
    world.admin.post(f"/admin/users/{world.admin.id}/status", {"status": "SUSPENDED"}, 409)


def test_meta_lists_catalogue(world):
    """Meta cevabı kategorileri, 81 ili ve rozetleri listeler (kural ayrıntısı sızmaz), sağlık ucu çalışır."""
    meta = world.client.get("/api/v1/meta").json()
    assert [c["code"] for c in meta["categories"]] == ["FOOD", "TEXTILE", "TECH", "FURNITURE", "BOOK", "OTHER"]
    assert len(meta["provinces"]) == 81 and "rule" not in str(meta["badges"]["FIRST_STEP"])
    assert world.client.get("/api/v1/health").json()["status"] == "ok"
