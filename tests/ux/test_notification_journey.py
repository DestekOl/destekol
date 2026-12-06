"""Bildirim yolculuğu testleri: bir bağışın her adımında DOĞRU kişi, DOĞRU ekrana açılan bir bildirim alır.

Uygulamada push bildirimi yok; kullanıcı gelişmeleri gelen kutusundan ve zildeki sayıdan öğrenir. Bu yüzden
"sıra kimde?" sorusunun cevabı bildirimlerdir. Bir adımda bildirim eksikse kullanıcı beklemede kalır (ör. talebi
onaylandığı hâlde haberi olmaz ve buluşmaya gelmez). Testler kişinin gelen kutusuna, uygulamanın kullandığı API
üzerinden bakar.
"""
from __future__ import annotations

from tests.conftest import code_of


def inbox(person) -> list[dict]:
    """Kişinin gelen kutusu, eskiden yeniye sıralı (API yeniden eskiye verir)."""
    return list(reversed(person.get("/notifications")))


def kinds(person) -> list[str]:
    """Gelen kutusundaki bildirim türleri; hoş geldin bildirimi hariç (her hesapta vardır)."""
    return [n["kind"] for n in inbox(person) if n["kind"] != "user.welcome"]


def test_offer_journey_tells_each_side_what_happened(world):
    """Bağış yolculuğu: talep -> onay -> buluşma -> mesaj -> teslim. Her adımın haberi karşı tarafa gider."""
    giver, receiver = world.person("Ayşe"), world.person("Mehmet")
    listing = world.listing(giver, title="Kışlık mont", category="TEXTILE", quantity=2)
    base_giver = kinds(giver)                                  # ilan onayı bildirimi zaten var

    request_id = world.request(receiver, listing)
    assert kinds(giver)[len(base_giver):] == ["request.received_offer"]

    giver.post(f"/requests/{request_id}/decision", {"decision": "APPROVE"})
    assert kinds(receiver) == ["request.approved"]

    point = world.safe_point("Sivas Belediyesi")
    giver.post(f"/requests/{request_id}/meeting", {"safe_point_id": point})
    assert kinds(receiver)[-1] == "meeting.set"

    receiver.post(f"/requests/{request_id}/messages", {"body": "Yarın 17:00 uygun mu?"}, 201)
    assert kinds(giver)[-1] == "message.new"

    world.deliver(giver, receiver, request_id)
    assert kinds(receiver)[-1] == "request.delivered"
    assert "request.delivered" in kinds(giver) and kinds(giver)[-1] == "badge.awarded"

    # Talep adımlarının hepsi o talebin ekranına açılır ve gövdede ilanın adı geçer.
    for person in (giver, receiver):
        for n in inbox(person):
            if n["kind"].startswith(("request.", "meeting.", "message.")):
                assert (n["target_type"], n["target_id"]) == ("request", request_id), n
                assert "\"Kışlık mont\"" in n["body"], n


def test_need_journey_uses_need_words(world):
    """İhtiyaç ilanına gelen teklif "talep" değil "destek teklifi" diye duyurulur; kullanıcı kendi dilini görür."""
    needy, helper = world.person("Mehmet"), world.person("Ayşe")
    listing = world.listing(needy, kind="NEED", title="Ders için dizüstü bilgisayar", category="TECH")
    world.request(helper, listing)
    last = inbox(needy)[-1]
    assert last["kind"] == "request.received_need"
    assert last["title"] == "İhtiyacınıza destek teklifi"


def test_rejection_is_told_gently_and_points_to_the_request(world):
    """Reddedilen talep sahibine bildirilir; dil kırıcı değildir ("yanıtlandı") ve talebe açılır."""
    giver, receiver = world.person(), world.person()
    request_id = world.request(receiver, world.listing(giver))
    giver.post(f"/requests/{request_id}/decision", {"decision": "REJECT"})
    last = inbox(receiver)[-1]
    assert last["kind"] == "request.rejected" and last["title"] == "Talebiniz yanıtlandı"
    assert (last["target_type"], last["target_id"]) == ("request", request_id)


def test_cancelling_tells_the_other_side(world):
    """Talep eden vazgeçerse ilan sahibi haberdar olur ve ayrılan adet ilana geri döner."""
    giver, receiver = world.person(), world.person()
    listing = world.listing(giver, quantity=2)
    request_id = world.approved(giver, receiver, listing)
    receiver.post(f"/requests/{request_id}/cancel")
    assert kinds(giver)[-1] == "request.cancelled"
    assert giver.get(f"/listings/{listing['id']}")["remaining_quantity"] == 2


def test_unread_counter_follows_the_inbox(world):
    """Zildeki sayı okunmamış bildirim sayısına eşittir; bildirimi açmak sayıyı bir azaltır."""
    giver, receiver = world.person(), world.person()
    world.request(receiver, world.listing(giver))
    unread = [n for n in giver.get("/notifications") if n["read_at"] is None]
    assert giver.get("/notifications/unread-count")["count"] == len(unread) >= 1
    giver.post(f"/notifications/{unread[0]['id']}/read", expect=204)
    assert giver.get("/notifications/unread-count")["count"] == len(unread) - 1


def test_strangers_are_not_notified(world):
    """Talebin tarafı olmayan üçüncü kişi hiçbir adımda bildirim almaz (gizlilik)."""
    giver, receiver, stranger = world.person(), world.person(), world.person()
    request_id = world.approved(giver, receiver, world.listing(giver))
    world.deliver(giver, receiver, request_id)
    assert kinds(stranger) == []
    assert code_of(stranger.call("GET", f"/requests/{request_id}", 404)) is not None
