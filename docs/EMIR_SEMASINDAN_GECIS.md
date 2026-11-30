# İlk şemadan geçiş

Bu backend, Emir Elbay'ın [destekol-veritabani](https://github.com/EmirElbay/destekol-veritabani) deposundaki
(commit `0ed9990`) şema ve fikirler üzerine kuruldu: adetli stok, tetikleyiciyle stok düşme/iade, yönetici ön onayı,
bağış puanı, buluşma ve teslim kodu, sistem logu.

## Tablo ve kolon eşlemesi

| İlk şema | Bu depo | Değişiklik |
| --- | --- | --- |
| `Kullanicilar` | `users` | |
| `Ad`, `Soyad` | `first_name`, `last_name` | |
| `TC_No` | `tc_hash`, `tc_masked` | Düz numara yerine HMAC özeti; kayıtta zorunlu değil |
| `Sifre_Hash` | `password_hash` | SHA-256 yerine tuzlu scrypt |
| `Rol` (Bagisci/BagisAlan/Ikisi_De) | `role` (USER/ADMIN) | Veren/alan talepte belirlenir; yönetici rolü eklendi |
| `Bagis_Yapma_Sayisi`, `Bagis_Alma_Sayisi`, `Puan_Durumu` | `given_count`, `received_count`, `points` | |
| `Kategoriler` | `categories` | `code`, `icon`, `perishable`, `active` eklendi |
| `Ilanlar` | `listings` | `kind` (bağış / ihtiyaç), konum, fotoğraf, süre eklendi |
| `Ozellikler` (JSON) | `tags` + `listing_tags` | M:N, aranabilir |
| `Toplam_Adet`, `Kalan_Adet` | `total_quantity`, `remaining_quantity` | |
| `Onay_Durumu` (0/1/herhangi) | `review_status` | PENDING / APPROVED / REJECTED |
| `Ilan_Durumu` | `status` | COMPLETED, EXPIRED, REMOVED eklendi |
| `Talepler` | `requests` | Durum makinesi |
| `Bulusmalar` | `meetings` | Serbest adres yerine kayıtlı güvenli nokta |
| `Teslim_Kodu` | `handovers` | QR + PIN, onayda oluşur |
| `Sistem_Loglari` | `audit_logs` | Yalnız eklenir, IP doldurulur |
| yok | `addresses`, `verification_codes`, `quota_uses`, `safe_points`, `messages`, `ratings`, `user_badges`, `reports`, `point_rules`, `notifications` | Destekol_Example'dan |

## Uç eşlemesi

| İlk API | Yeni API |
| --- | --- |
| `POST /api/kullanici/ekle` | `POST /api/v1/auth/register` |
| `POST /api/login` | `POST /api/v1/auth/login` |
| `PUT /api/kullanici/guncelle` | `PATCH /api/v1/auth/me` |
| `GET /api/kullanici/{id}/ilanlar` | `GET /api/v1/listings/mine` |
| `GET /api/kullanici/{id}/talepler` | `GET /api/v1/requests?direction=incoming` / `outgoing` |
| `GET /api/kategoriler` | `GET /api/v1/categories` |
| `POST /api/ilan/ekle` | `POST /api/v1/listings` |
| `GET /api/ilanlar/aktif` | `GET /api/v1/listings` |
| `GET /api/ilanlar/onay-bekleyen` | `GET /api/v1/admin/listings?review_status=PENDING` |
| `PATCH /api/ilan/onayla/{id}` | `POST /api/v1/admin/listings/{id}/review` |
| `DELETE /api/ilan/sil/{id}` | `POST /api/v1/listings/{id}/close` |
| `POST /api/talep/olustur` | `POST /api/v1/listings/{id}/requests` |
| `POST /api/talep/onayla` | `POST /api/v1/requests/{id}/decision` |
| `DELETE /api/talep/sil/{id}` | `POST /api/v1/requests/{id}/cancel` |
| `POST /api/bulusma/olustur` | `POST /api/v1/requests/{id}/meeting` |
| `POST /api/bulusma/teslim-onayla` | `POST /api/v1/handover` |
| `GET /api/sistem/loglar` | `GET /api/v1/admin/audit` |

## Giderilen pürüzler

"Denendi" işaretli satırlar ilk API çalıştırılarak doğrulandı (2026-11-30).

| # | Bulgu | Kanıt | Çözüm | Koruyan test |
| --- | --- | --- | --- | --- |
| 1 | Oturum ve yetki yok: kimlik istek gövdesinden alınıyor, başkasının e-postası değiştirilebiliyor | Denendi | JWT, sahiplik denetimi | `test_every_private_route_needs_a_token` |
| 2 | İlan onayı ve sistem logları herkese açık | Denendi | `ADMIN` rolü | `test_every_admin_route_rejects_members` |
| 3 | Talepler ucu başkasının teslim kodunu gösteriyor; kod buluşmayı açana dönüyor | Denendi | Kodu yalnız alan görür | `test_code_is_private_and_locked_after_failures` |
| 4 | Onaylanmamış talep teslim edilip puan kazandırıyor | Denendi | Durum makinesi + kullanılmış kod şartı | `test_illegal_transitions`, `test_delivery_needs_a_used_code` |
| 5 | Negatif adetli talep stoğu artırıyor (2'den 4'e) | Denendi | `CHECK (quantity >= 1)` + API doğrulaması | `test_request_quantity_must_fit` |
| 6 | Onaylı talep silinince stok iade edilmiyor | Denendi | Silme yok; iptal tetikleyiciyle iade eder | `test_stock_is_returned_when_an_agreement_is_cancelled` |
| 7 | Parola tuzsuz SHA-256: aynı parola aynı özet | Denendi | scrypt + tuz | `test_passwords_are_salted` |
| 8 | T.C. numarası düz metin, algoritma denetimi yok (`abc1` kabul) | Denendi | Algoritma + HMAC | `test_identity_flow_never_stores_the_number` |
| 9 | Geçersiz e-posta, 1 karakter parola, `dun` tarihi kabul | Denendi | Pydantic + CHECK | `test_register_rejects` |
| 10 | Adedi 0 olan ilan açılıyor ve "Aktif" kalıyor | Denendi | `CHECK BETWEEN 1 AND 100` | `test_listing_quantity_bounds` |
| 11 | Aynı kişi aynı ilana sınırsız talep açıyor | Denendi | Kısmi benzersiz indeks | `test_concurrent_duplicate_requests_create_one` |
| 12 | Olmayan ilan/kullanıcı için "başarılı" yanıtı; `Onay_Durumu = 77` | Denendi | 404 / CHECK | `test_request_rules`, `test_listing_is_hidden_until_approved` |
| 13 | Geçersiz rol hatası "e-posta kayıtlı" diye dönüyor | Denendi | Her kısıtın kendi mesajı | `test_duplicate_email_and_phone_have_their_own_message` |
| 14 | `Delete.py` bağlantı kodunu kopyalıyor; SQL üç dosyada dağınık | Kod | Tek `open_connection`, repository katmanı | |
| 15 | Teslim koduna deneme sınırı yok | Kod | 5 hatada kilit, sabit zamanlı karşılaştırma | `test_code_is_private_and_locked_after_failures` |
| 16 | Log satırlarında IP hiç dolmuyor, log değiştirilebiliyor | Kod | IP + yalnız-ekle tetikleyicisi | `test_audit_records_actor_and_address` |
| 17 | `CORS *` + `allow_credentials` | Kod | `.env` ile açık liste | |
| 18 | Migration yok; `test.py` gerçek veritabanına yazan elle betik | Kod | `db/migrate.py`, pytest | `test_migrations_run_once_and_detect_edits` |
| 19 | README'de klonlama ve Swagger bağlantıları eksik | Kod | Yeni README | |
