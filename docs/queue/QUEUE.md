# Queue

Project: Destekol-Backend · Archive: [SUMMARY](SUMMARY.md) · Window: last 50 items

## Index

| # | Title | Status | Opened |
| --- | --- | --- | --- |
| [Q1](#q1) | Build a complete backend on top of Emir's schema | verified | 2026-11-30 |
| [Q2](#q2) | Keep every Destekol_Example feature, QR handover included | verified | 2026-11-30 |
| [Q3](#q3) | One category table with multivalued tags | verified | 2026-11-30 |

## Items

### Q1

> arkadaşım bir db tasarımı ve kendince bir backend hazırlamış bende pürüzleri giderip tam bir backend hazırlamak istiyorum çok açıklayyıcı ve belirgin bir repo kuralım ayrı ayrı db api vb gibi githubada yükleyeceğiz

- Change: `db/` (8 migrations), `api/` (65 endpoints), `tests/`, `docs/`. Findings in the first API: [list](../EMIR_SEMASINDAN_GECIS.md).
- Evidence: `python -m pytest` passes, live server smoke test.
- Not verified: web and mobile clients are not connected to this API yet.

### Q2

> qr teslimat işi felan vardı examplede onların hepsi olsun

- Change: all 55 endpoints of the example have a counterpart; QR/PIN handover, safe points, chat, ratings, badges, quota, reports.
- Evidence: route lists compared, `tests/api/test_requests.py`.

### Q3

> bence kategoriler için tek tablo ve değişken multivalued etiketler mantıklı olmazmı

- Change: `categories` (one per listing), `tags(key, value)` + `listing_tags` replace the JSON column.
- Evidence: `test_tags_are_multivalued_and_searchable`.
