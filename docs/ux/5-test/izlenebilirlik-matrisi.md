# İzlenebilirlik matrisi: kural → test

> Her kullanıcıya dönük kuralın hangi otomatik testle sınandığını gösterir. Bir kural değişince hangi testin güncelleneceği, bir test kırılınca hangi kullanıcı sözünün tehlikede olduğu buradan okunur. "Elle" yazan satırlar otomatik sınanamayan (görsel ya da cihaza bağlı) şeylerdir.
>
> Kural numaraları: [`../1-arastirma/proje-ozeti.md`](../1-arastirma/proje-ozeti.md), bölüm 3.

| # | Kural | Otomatik test | Elle denetim |
|---|---|---|---|
| 1 | Bağış ve ihtiyaç ilanı; ihtiyaçta roller ters | `tests/api/test_requests.py::test_need_listing_reverses_the_roles`, `tests/ux/test_notification_journey.py::test_need_journey_uses_need_words` | Talep ekranında "Veren (siz) / Alan (siz)" doğru mu |
| 2 | Doğrulanmadan ilan ve talep yok | `test_listings.py::test_unverified_account_cannot_post` | Doğrulama ekranına yönlendirme |
| 3 | Yönetici onayından sonra yayın; reddedilen düzeltilip yeniden gönderilir | `test_listings.py::test_listing_is_hidden_until_approved`, `::test_rejected_listing_can_be_fixed_and_resubmitted`, `::test_review_can_be_switched_off` | — |
| 4 | Haftalık hak 3 / 6, bağış haktan düşmez | `test_listings.py::test_weekly_quota_limits_asking_not_giving`, `test_requests.py::test_request_quota`, `::test_failed_request_does_not_use_quota`, `test_accounts.py::test_identity_flow_never_stores_the_number` (6'ya çıkış) | İlanlarım'daki hak yazısı |
| 5 | Adetli ilan, stok ayırma ve iade | `test_requests.py::test_stock_is_returned_when_an_agreement_is_cancelled`, `::test_concurrent_approvals_never_oversell`, `tests/db/test_schema.py::test_approval_reserves_and_cancel_releases_stock` | — |
| 6 | Sınırsız bağış | `test_listings.py::test_unlimited_is_for_offers_only`, `test_requests.py::test_unlimited_offer_never_runs_out` | — |
| 7 | Gıda kısa ömürlü, hijyen beyanı | `test_listings.py::test_food_is_short_lived` | "Hijyen beyanı verildi" etiketi |
| 8 | Çok değerli etiket, en fazla 12 | `test_listings.py::test_tags_are_multivalued_and_searchable`, `::test_too_many_tags_are_rejected` | — |
| 9 | Durum alanı kategoriye bağlı | `test_listings.py::test_condition_follows_the_category_flag` | — |
| 10 | Konum yuvarlanmış | `test_listings.py::test_location_is_rounded_for_others_and_radius_works` | "Yaklaşık konum" yazısı |
| 11 | QR / PIN, kod yalnız alana, 5 hatada kilit, tek kullanım | `test_requests.py::test_full_delivery_by_qr`, `::test_delivery_by_pin_needs_the_request_id`, `::test_code_is_private_and_locked_after_failures`, `::test_no_code_before_approval` | Gerçek telefonda QR okutma |
| 12 | Güvenli nokta önerisi | `test_requests.py::test_safe_points_are_ranked_and_meeting_is_planned` | Haritada iğne |
| 13 | Gelmedi bildirimi ve stok iadesi | `test_requests.py::test_no_show_returns_stock_and_names_the_absent_side` | Bulgu B3, B4 |
| 14 | Mesajlar özel, talep bitince kapanır | `test_requests.py::test_messages_are_private_and_closed_with_the_request` | — |
| 15 | Karşılıklı puan, birlikte açılır | `test_trust_admin.py::test_rating_is_mutual_and_revealed_together`, `::test_rating_needs_delivery_and_membership` | Bulgu B8 |
| 16 | Adet başına 10 puan | `test_requests.py::test_full_delivery_by_qr` (3 adet → 30), `test_schema.py::test_point_rule_is_data` | Profil sayıları |
| 17 | 9 rozet, eşikleri ve metinleri | `tests/ux/test_badges.py` (7 test), `tests/ux/test_app_contract.py::test_badge_texts_tell_the_real_rule`, `test_accounts.py::test_student_mail_and_badge` | Profilde rozet görünümü |
| 18 | T.C. saklanmaz | `test_accounts.py::test_identity_flow_never_stores_the_number` | — |
| 19 | Şikâyet, tek açık şikâyet | `test_trust_admin.py::test_reports_are_deduplicated_flagged_and_resolved` | — |
| 20 | Denetim kaydı değiştirilemez | `test_schema.py::test_audit_log_is_append_only`, `test_trust_admin.py::test_audit_records_actor_and_address` | — |
| 21 | Her adım bildirilir, bildirim doğru sayfaya açılır | `tests/ux/test_notification_journey.py` (6 test), `tests/ux/test_app_contract.py::test_every_notification_target_opens_a_screen`, `test_trust_admin.py::test_notifications_belong_to_their_owner` | Zildeki sayı |
| — | Her simge uygulamada çizilebilir | `tests/ux/test_app_contract.py::test_every_catalogue_icon_has_an_app_icon`, `::test_admin_icon_picker_only_offers_drawable_icons` | — |
| — | Her hatanın Türkçe mesajı var | `tests/ux/test_app_contract.py::test_every_error_the_server_raises_has_a_message`, `::test_error_codes_the_app_checks_exist_on_the_server` | Bulgu B5 |
| — | Renk kontrastı | — (betik: `kontrast_hesapla.py`) | Bulgu B2, B6, B7, B12 |
| — | Ekran okuyucu adları | — (betik: `erisilebilirlik_denetimi.py`) | Bulgu B1 |
