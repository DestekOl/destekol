"""Talep testleri: teslim (QR ve PIN), roller, kota, stok, eşzamanlılık, buluşma, gelmedi ve mesajlaşma.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import code_of


def in_hours(hours: float) -> str:
    """Şimdiden verilen saat sonrasını saat dilimli metin olarak verir."""
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()


def test_full_delivery_by_qr(world):
    """Baştan sona teslim: talep, onay, QR ile teslim, puan, sayaç, stok, rozet. QR ikinci kez kullanılamaz."""
    giver, receiver = world.person(), world.person()
    listing = world.listing(giver, quantity=5, title="Kışlık mont", category="TEXTILE")
    request_id = world.request(receiver, listing, 3)
    assert giver.get("/requests", params={"direction": "incoming"})[0]["id"] == request_id
    giver.post(f"/requests/{request_id}/decision", {"decision": "APPROVE"})
    code = receiver.get(f"/requests/{request_id}/handover")
    assert code["payload"].startswith("DESTEKOL:") and "<svg" in code["qr_svg"] and len(code["pin"]) == 6
    done = giver.post("/handover", {"code": code["payload"]})
    assert (done["status"], done["my_role"]) == ("DELIVERED", "GIVER")
    me = giver.get("/auth/me")
    assert (me["points"], me["given_count"]) == (30, 3) and receiver.get("/auth/me")["received_count"] == 3
    after = giver.get(f"/listings/{listing['id']}")
    assert (after["remaining_quantity"], after["status"]) == (2, "ACTIVE")
    assert "FIRST_STEP" in [b["code"] for b in giver.get(f"/users/{giver.id}/profile")["badges"]]
    assert giver.post("/handover", {"code": code["payload"]}, 400)["code"] == "handover.invalid_code"


def test_delivery_by_pin_needs_the_request_id(world):
    """PIN tek başına çalışmaz, talep numarasıyla birlikte çalışır."""
    giver, receiver = world.person(), world.person()
    request_id = world.approved(giver, receiver, world.listing(giver))
    pin = receiver.get(f"/requests/{request_id}/handover")["pin"]
    giver.post("/handover", {"code": pin}, 400)
    assert giver.post("/handover", {"code": pin, "request_id": request_id})["status"] == "DELIVERED"


def test_need_listing_reverses_the_roles(world):
    """İhtiyaç ilanında roller ters çalışır: yardım eden verendir ve puanı o alır, kodu ilan sahibi görür. Yardım etmek kotadan düşmez."""
    needy, helper = world.person(), world.person()
    request_id = world.approved(needy, helper, world.listing(needy, kind="NEED"))
    assert helper.get(f"/requests/{request_id}")["my_role"] == "GIVER"
    assert helper.call("GET", f"/requests/{request_id}/handover").status_code == 403
    world.deliver(helper, needy, request_id)
    assert helper.get("/auth/me")["points"] == 10 and helper.get("/quota")["used"] == 0


def test_code_is_private_and_locked_after_failures(world):
    """Teslim kodunu yalnız alan görür. Yabancı ve alan teslim edemez. Üst üste yanlış denemede veren kilitlenir, kod hiçbir listede sızmaz."""
    giver, receiver, stranger = world.person(), world.person(), world.person()
    request_id = world.approved(giver, receiver, world.listing(giver))
    payload = receiver.get(f"/requests/{request_id}/handover")["payload"]
    assert giver.call("GET", f"/requests/{request_id}/handover").status_code == 403
    assert stranger.call("GET", f"/requests/{request_id}/handover").status_code == 404
    assert stranger.post("/handover", {"code": payload}, 400)["code"] == "handover.invalid_code"
    assert receiver.post("/handover", {"code": payload}, 400)["code"] == "handover.invalid_code"
    for _ in range(world.settings.handover_max_failures):
        giver.post("/handover", {"code": "000000x", "request_id": request_id}, 400)
    assert giver.post("/handover", {"code": payload}, 429)["code"] == "handover.locked"
    assert payload.removeprefix("DESTEKOL:") not in str(giver.get("/requests")) + str(receiver.get("/requests"))


def test_no_code_before_approval(world):
    """Talep onaylanmadan teslim kodu yoktur (409)."""
    giver, receiver = world.person(), world.person()
    request_id = world.request(receiver, world.listing(giver))
    assert code_of(receiver.call("GET", f"/requests/{request_id}/handover", 409)) == "handover.not_ready"


@pytest.mark.parametrize("quantity", [0, -2, 101])
def test_request_quantity_is_validated(world, quantity):
    """Talep adedi 1 ile 100 arasında olmalı."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner, quantity=5)
    user.call("POST", f"/listings/{listing['id']}/requests", 422, json={"quantity": quantity})


def test_request_rules(world):
    """Kendi ilanına, stoktan fazlasına ve onaysız ilana talep gönderilemez. Aynı ilana ikinci açık talep olmaz, olmayan ilana 404 verilir."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner, quantity=2)
    url = f"/listings/{listing['id']}/requests"
    assert code_of(owner.call("POST", url, 409, json={})) == "request.own_listing"
    assert code_of(user.call("POST", url, 409, json={"quantity": 3})) == "request.insufficient_stock"
    user.post(url, {}, 201)
    assert code_of(user.call("POST", url, 409, json={})) == "request.already_requested"
    assert user.get(f"/listings/{listing['id']}/my-request")["status"] == "PENDING"
    pending = world.listing(owner, approve=False)
    assert code_of(user.call("POST", f"/listings/{pending['id']}/requests", 409, json={})) == "request.listing_unavailable"
    assert user.call("POST", "/listings/999/requests", json={}).status_code == 404


def test_failed_request_does_not_use_quota(world):
    """Reddedilen talep kotadan düşmez (işlem geri alınır)."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner)
    user.call("POST", f"/listings/{listing['id']}/requests", 409, json={"quantity": 5})
    assert user.get("/quota")["used"] == 0


def test_request_quota(world):
    """Haftalık kota dolunca yeni talep 429 verir ve kayıt oluşmaz."""
    owner, user = world.person(), world.person()
    listings = [world.listing(owner, title=f"Kitap {n}") for n in range(world.settings.weekly_quota_basic + 1)]
    for listing in listings[:-1]:
        world.request(user, listing)
    url = f"/listings/{listings[-1]['id']}/requests"
    assert code_of(user.call("POST", url, 429, json={})) == "quota.exceeded"
    assert world.db.execute("SELECT count(*) FROM requests").fetchone()[0] == world.settings.weekly_quota_basic


def test_only_the_owner_decides_and_only_once(world):
    """Talebe yalnız ilan sahibi yanıt verir (talep eden 403, yabancı 404). Aynı talebe ikinci yanıt 409 verir."""
    owner, user, stranger = world.person(), world.person(), world.person()
    request_id = world.request(user, world.listing(owner))
    url, body = f"/requests/{request_id}/decision", {"decision": "APPROVE"}
    assert user.call("POST", url, json=body).status_code == 403
    assert stranger.call("POST", url, json=body).status_code == 404
    owner.post(url, body)
    assert code_of(owner.call("POST", url, 409, json=body)) == "request.not_pending"


def test_stock_is_returned_when_an_agreement_is_cancelled(world):
    """Onaylı talebin iptali stoğu geri verir ve ilanı yeniden açar, teslim kodu geçersiz olur, ikinci iptal 409 verir."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner, quantity=2)
    request_id = world.approved(owner, user, listing, 2)
    assert owner.get(f"/listings/{listing['id']}")["status"] == "EXHAUSTED"
    user.post(f"/requests/{request_id}/cancel")
    after = owner.get(f"/listings/{listing['id']}")
    assert (after["remaining_quantity"], after["status"]) == (2, "ACTIVE")
    assert code_of(user.call("GET", f"/requests/{request_id}/handover", 409)) == "handover.not_ready"
    assert user.call("POST", f"/requests/{request_id}/cancel").status_code == 409


def test_owner_answers_pending_with_a_decision_not_a_cancel(world):
    """İlan sahibi bekleyen talebi iptal edemez, kabul veya ret ile yanıtlar."""
    owner, user = world.person(), world.person()
    request_id = world.request(user, world.listing(owner))
    assert code_of(owner.call("POST", f"/requests/{request_id}/cancel", 409)) == "request.use_decision"


def test_waiting_requests_survive_exhaustion_and_end_with_completion(world):
    """Stok tükenince bekleyen talep durur ama onaylanamaz. Teslimle ilan tamamlanınca bekleyen talep kapanır."""
    owner, first, second = world.person(), world.person(), world.person()
    listing = world.listing(owner)
    waiting = world.request(second, listing)
    request_id = world.approved(owner, first, listing)
    assert second.get(f"/requests/{waiting}")["status"] == "PENDING"
    assert code_of(owner.call("POST", f"/requests/{waiting}/decision", 409, json={"decision": "APPROVE"})) \
        == "request.insufficient_stock"
    world.deliver(owner, first, request_id)
    assert owner.get(f"/listings/{listing['id']}")["status"] == "COMPLETED"
    assert second.get(f"/requests/{waiting}")["status_reason"] == "LISTING_COMPLETED"


def test_concurrent_approvals_never_oversell(world):
    """Aynı anda gelen sekiz onay, 3 adetlik stoktan fazlasını satamaz (3 başarılı, 5 çakışma)."""
    owner = world.person()
    listing = world.listing(owner, quantity=3)
    ids = [world.request(world.person(), listing) for _ in range(8)]
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda i: owner.call("POST", f"/requests/{i}/decision",
                                                   json={"decision": "APPROVE"}).status_code, ids))
    assert sorted(codes) == [200] * 3 + [409] * 5
    assert owner.get(f"/listings/{listing['id']}")["remaining_quantity"] == 0


def test_concurrent_duplicate_requests_create_one(world):
    """Aynı kişinin aynı anda gönderdiği altı talepten yalnız biri kaydolur ve kotadan bir kez düşer."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner, quantity=10)
    with ThreadPoolExecutor(6) as pool:
        codes = list(pool.map(lambda _: user.call("POST", f"/listings/{listing['id']}/requests", json={}).status_code,
                              range(6)))
    assert sorted(codes) == [201] + [409] * 5
    assert user.get("/quota")["used"] == 1


def test_safe_points_are_ranked_and_meeting_is_planned(world):
    """Güvenli noktalar orta noktaya yakınlığa göre sıralanır. Buluşma yalnız onaylı talepte, geleceğe ve saat dilimiyle planlanır, yeniden planlama taşır, teslimde buluşma tamamlanır."""
    owner, user, stranger = world.person(), world.person(), world.person()
    far, near = world.safe_point("Uzak", 39.90, 37.30), world.safe_point("Yakın", 39.755, 37.027)
    request_id = world.request(user, world.listing(owner))
    url = f"/requests/{request_id}/meeting"
    body = {"safe_point_id": near, "meeting_at": in_hours(5)}
    assert code_of(owner.call("POST", url, 409, json=body)) == "meeting.not_approved"
    owner.post(f"/requests/{request_id}/decision", {"decision": "APPROVE"})
    assert [p["id"] for p in user.get(f"/requests/{request_id}/safe-points")] == [near, far]
    assert code_of(owner.call("POST", url, 422, json={**body, "meeting_at": in_hours(-1)})) == "meeting.in_past"
    assert owner.call("POST", url, json={**body, "meeting_at": "2999-01-01T10:00:00"}).status_code == 422
    assert stranger.call("POST", url, json=body).status_code == 404
    owner.post(url, {**body, "safe_point_id": far})
    meeting = owner.post(url, body)["meeting"]  # yeniden planlama buluşmayı taşır
    assert (meeting["safe_point"]["name"], meeting["status"], meeting["set_by_me"]) == ("Yakın", "SCHEDULED", True)
    world.deliver(owner, user, request_id)
    assert user.get(f"/requests/{request_id}")["meeting"]["status"] == "COMPLETED"


def test_no_show_returns_stock_and_names_the_absent_side(world):
    """Gelmedi bildirimi buluşma saatinden sonra yapılabilir: talep iptal olur, stok geri döner, gelmeyen taraf kaydedilir."""
    owner, user = world.person(), world.person()
    listing = world.listing(owner)
    request_id = world.approved(owner, user, listing)
    url = f"/requests/{request_id}/no-show"
    assert code_of(owner.call("POST", url, 409)) == "meeting.not_found"
    owner.post(f"/requests/{request_id}/meeting", {"safe_point_id": world.safe_point(), "meeting_at": in_hours(1)})
    assert code_of(owner.call("POST", url, 409)) == "meeting.too_early"
    world.db.execute("UPDATE meetings SET meeting_at = '2026-01-01T10:00:00.000Z'")
    result = owner.post(f"/requests/{request_id}/no-show")
    assert (result["status"], result["status_reason"]) == ("CANCELLED", "NO_SHOW")
    assert (result["meeting"]["status"], result["meeting"]["absent_user_id"]) == ("NO_SHOW", user.id)
    assert owner.get(f"/listings/{listing['id']}")["remaining_quantity"] == 1
    assert world.admin.get("/admin/overview")["no_shows"] == 1


def test_messages_are_private_and_closed_with_the_request(world):
    """Mesajlar yalnız taraflara görünür, okunmamış sayısı doğru işler, tek bildirim üretilir. Talep reddedilince yazışma kapanır ve mesaj metni denetim kaydına sızmaz."""
    owner, user, stranger = world.person(), world.person(), world.person()
    request_id = world.request(user, world.listing(owner))
    url = f"/requests/{request_id}/messages"
    user.post(url, {"body": "Merhaba"}, 201)
    user.post(url, {"body": "Hâlâ duruyor mu?"}, 201)
    user.post(url, {"body": "   "}, 422)
    assert owner.get(f"/requests/{request_id}")["unread_messages"] == 2
    assert [n["kind"] for n in owner.get("/notifications")].count("message.new") == 1
    assert [m["mine"] for m in owner.get(url)] == [False, False]
    assert owner.get(f"/requests/{request_id}")["unread_messages"] == 0
    assert user.get(url)[0]["read"] is True
    assert stranger.call("GET", url).status_code == 404
    owner.post(f"/requests/{request_id}/decision", {"decision": "REJECT"})
    assert code_of(user.call("POST", url, 409, json={"body": "?"})) == "message.closed"
    assert "Merhaba" not in str(world.admin.get("/admin/audit"))


def test_unlimited_offer_never_runs_out(world):
    """Sınırsız bağış ilanı (Q23): talepler ve teslimler stoğu düşürmez, ilan tükenmez ve kapanmaz; adet alanı yine de 'sınırsız' der."""
    giver = world.person()
    listing = world.listing(giver, unlimited=True)
    assert listing["unlimited"] is True
    # Her talep ilan başına en fazla 100 adet olabilir (talep şeması sınırı); sınırsız ilan bunu aşamaz ama tüketmez de.
    receivers = [world.person() for _ in range(3)]
    ids = [world.approved(giver, who, listing, 100) for who in receivers]
    mid = giver.get(f"/listings/{listing['id']}")
    assert (mid["status"], mid["unlimited"]) == ("ACTIVE", True)
    for who, request_id in zip(receivers, ids):
        world.deliver(giver, who, request_id)
    after = giver.get(f"/listings/{listing['id']}")
    assert (after["status"], after["unlimited"]) == ("ACTIVE", True)
    # Teslimlerden sonra da yeni talep alır.
    world.request(world.person(), listing, 5)
    # Onaylı talebi iptal etmek de stoğu bozmaz.
    extra = world.person()
    request_id = world.approved(giver, extra, listing, 7)
    extra.post(f"/requests/{request_id}/cancel")
    assert giver.get(f"/listings/{listing['id']}")["status"] == "ACTIVE"


def test_limited_offer_still_runs_out(world):
    """Sınırlı ilan eskisi gibi çalışır: stok biter, ilan EXHAUSTED olur ve unlimited false döner."""
    giver, receiver = world.person(), world.person()
    listing = world.listing(giver, quantity=2)
    assert listing["unlimited"] is False
    world.approved(giver, receiver, listing, 2)
    assert giver.get(f"/listings/{listing['id']}")["status"] == "EXHAUSTED"
