"""Boş bir yerel veritabanını örnek hesap, ilan ve taleplerle doldurur. Veri gerçek API üzerinden girilir.

Neden API: kurallar (doğrulama, trigger, kota) gerçekten çalışsın, böylece örnek veri her zaman tutarlı olur ve
sunum sırasında canlı gösterilebilir. Sahte veri doğrudan SQL ile yazılmaz (yönetici rolü hariç, onu API vermez).
Kullanım: python -m tools.seed_demo        (requirements-dev.txt ve APP_ENV=local gerekir)
"""
from __future__ import annotations

import sys

from fastapi.testclient import TestClient

from api.config.settings import load_settings
from api.core.database import connect
from api.main import API_PREFIX, create_app

# Bütün demo hesapların ortak parolası ve e-posta alan adı (admin@demo.destekol.com.tr gibi).
PASSWORD = "Demo12345"
DOMAIN = "demo.destekol.com.tr"

# Demo kişiler: anahtar -> (ad, soyad, telefon, ek kayıt alanları). dernek kurumsal hesaptır.
PEOPLE = {
    "admin": ("Yönetici", "Destekol", "05320000001", {}),
    "ayse": ("Ayşe", "Kaya", "05321112233", {}),
    "mehmet": ("Mehmet", "Demir", "05332223344", {}),
    "dernek": ("Zeynep", "Arslan", "05343334455",
               {"account_type": "ORGANIZATION", "organization_name": "Örnek Yardım Derneği"}),
}

# Sivas'taki herkese açık yerler. Koordinatlar yaklaşıktır, gösterim amaçlı demo verisidir.
SAFE_POINTS = (
    ("Sivas Emniyet Müdürlüğü", "POLICE", "İstasyon Cd.", 39.7469, 37.0128),
    ("Sivas Belediyesi Hizmet Binası", "MUNICIPALITY", "Hükümet Meydanı", 39.7497, 37.0166),
    ("Cumhuriyet Üniversitesi Ana Giriş", "CAMPUS", "Kampüs Kapısı", 39.7038, 37.0270),
    ("PTT Sivas Merkez Şube", "PTT", "Atatürk Cd.", 39.7489, 37.0186),
)

# Demo ilanlar: (sahibi, tür, kategori, başlık, adet, etiketler).
LISTINGS = (
    ("ayse", "OFFER", "TEXTILE", "Kışlık mont", 3, [("renk", "siyah"), ("renk", "lacivert"), ("beden", "m")]),
    ("ayse", "OFFER", "BOOK", "Calculus ders kitabı", 1, [("yazar", "Thomas"), ("dil", "türkçe")]),
    ("mehmet", "NEED", "TECH", "Ders için dizüstü bilgisayar", 1, [("ram", "8 gb")]),
    ("dernek", "OFFER", "FOOD", "Erzak kolisi", 20, [("içerik", "bakliyat"), ("içerik", "makarna")]),
    ("dernek", "OFFER", "FURNITURE", "Çalışma masası", 2, [("malzeme", "ahşap")]),
)


class Demo:
    """Demo verisini API üzerinden kuran yardımcı. Her kişinin oturum anahtarını ve adres numarasını hatırlar."""

    def __init__(self) -> None:
        """Ayarları okur (yalnız local ortamda çalışır), uygulamayı test istemcisiyle kurar."""
        self.settings = load_settings()
        if not self.settings.is_local:
            sys.exit("demo data is only for APP_ENV=local")
        self.client = TestClient(create_app(self.settings))
        self.tokens: dict[str, str] = {}
        self.addresses: dict[str, int] = {}

    def call(self, who: str | None, method: str, path: str, body: dict | None = None) -> dict:
        """API'yi verilen kişi adına çağırır (who None ise girişsiz). Hata cevabında betiği durdurur."""
        headers = {"Authorization": f"Bearer {self.tokens[who]}"} if who else {}
        response = self.client.request(method, API_PREFIX + path, json=body, headers=headers)
        if response.status_code >= 400:
            sys.exit(f"{method} {path}: {response.status_code} {response.text}")
        return response.json()

    def people(self) -> None:
        """Kişileri kaydeder, e-posta ve telefonlarını doğrular, birer adres ekler ve admin'e yönetici rolü verir."""
        for index, (key, (first, last, phone, extra)) in enumerate(PEOPLE.items()):
            data = self.call(None, "POST", "/auth/register", {
                "first_name": first, "last_name": last, "email": f"{key}@{DOMAIN}", "phone": phone,
                "password": PASSWORD, "kvkk_consent": True, **extra})
            self.tokens[key] = data["access_token"]
            for channel in ("email", "phone"):
                code = self.call(key, "POST", f"/verify/{channel}/send")["dev_code"]
                self.call(key, "POST", f"/verify/{channel}/confirm", {"code": code})
            self.addresses[key] = self.call(key, "POST", "/addresses", {
                "title": "Ev", "city": "Sivas", "district": "Merkez",
                "latitude": 39.7505 + index * 0.004, "longitude": 37.0150 + index * 0.005})["id"]
        # Yönetici rolünü API vermez, bu yüzden tek istisna olarak veritabanında elle verilir.
        conn = connect(self.settings.database_path)
        conn.execute("UPDATE users SET role = 'ADMIN' WHERE email = ?", (f"admin@{DOMAIN}",))
        conn.close()

    def content(self) -> None:
        """Güvenli noktaları, ilanları ve bir örnek talep akışını (talep, onay, buluşma, mesaj) oluşturur."""
        for name, kind, address, lat, lon in SAFE_POINTS:
            self.call("admin", "POST", "/admin/safe-points", {
                "name": name, "type": kind, "city": "Sivas", "district": "Merkez", "address": address,
                "latitude": lat, "longitude": lon})
        ids = []
        for owner, kind, category, title, quantity, tags in LISTINGS:
            listing = self.call(owner, "POST", "/listings", {
                "kind": kind, "category": category, "title": title, "quantity": quantity,
                "hygiene_confirmed": category == "FOOD", "address_id": self.addresses[owner],
                "tags": [{"key": k, "value": v} for k, v in tags]})
            ids.append(listing["id"])
        # Son ilan bilerek onaylanmaz: yönetici ekranında inceleme kuyruğunda gösterilecek bir şey kalsın.
        for listing_id in ids[:-1]:
            self.call("admin", "POST", f"/admin/listings/{listing_id}/review", {"decision": "APPROVE"})
        request = self.call("mehmet", "POST", f"/listings/{ids[0]}/requests", {"quantity": 1, "note": "Beden M uygun."})
        self.call("ayse", "POST", f"/requests/{request['id']}/decision", {"decision": "APPROVE"})
        point = self.call("ayse", "GET", f"/requests/{request['id']}/safe-points")[0]
        self.call("ayse", "POST", f"/requests/{request['id']}/meeting", {"safe_point_id": point["id"]})
        self.call("mehmet", "POST", f"/requests/{request['id']}/messages", {"body": "Yarın 17:00 uygun mu?"})


def main() -> None:
    """Demo verisini kurar ve giriş bilgilerini yazdırır."""
    demo = Demo()
    demo.people()
    demo.content()
    print("accounts:", ", ".join(f"{key}@{DOMAIN}" for key in PEOPLE), "| password:", PASSWORD)


if __name__ == "__main__":
    main()
