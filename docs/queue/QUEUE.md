# Queue

Project: Destekol-Backend · Archive: [SUMMARY](SUMMARY.md) · Window: last 50 items

## Index

| # | Title | Status | Opened |
| --- | --- | --- | --- |
| [Q1](#q1) | Build a complete backend on top of Emir's schema | verified | 2026-11-30 |
| [Q2](#q2) | Keep every Destekol_Example feature, QR handover included | verified | 2026-11-30 |
| [Q3](#q3) | One category table with multivalued tags | verified | 2026-11-30 |
| [Q4](#q4) | Draw all tables with sample values | verified | 2026-11-30 |
| [Q5](#q5) | Attributes are always column headings | verified | 2026-11-30 |
| [Q6](#q6) | More detailed Turkish comments in code and database | verified | 2026-12-01 |
| [Q7](#q7) | Flutter client for desktop, Android and web | verified | 2026-12-01 |
| [Q8](#q8) | Leave no fake data in the database | verified | 2026-12-01 |
| [Q9](#q9) | Move user verification data to its own table | verified | 2026-12-01 |
| [Q10](#q10) | Publish the whole project to the organization as `destekol` | in-progress | 2026-12-01 |
| [Q11](#q11) | Hide the server address from normal users | verified | 2026-12-01 |
| [Q12](#q12) | Host on GitHub and attach the domain | superseded by Q13 | 2026-12-01 |
| [Q13](#q13) | Host on the own computer through Cloudflare Tunnel | verified | 2026-12-01 |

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

### Q4

> bana örnek değerlerle tüm tabloları çizip verirmisin anlatım kolaylığı için

- Change: `tools/draw_tables.py` plays a story through the API on a temporary database and draws all 19 tables; output `docs/tablolar.pdf`.
- Evidence: every table has rows (asserted), both drift views are empty (asserted), all pages checked by eye.

### Q5

> niyee nitelikler bazı tablolarda satır bazılarında sütun başında hep sütun başında çizilmeli

- Cause: tables with 12+ columns were drawn sideways to fit the page width.
- Change: sideways drawing removed; wide tables continue below in parts, repeating the key column.
- Evidence: all pages checked by eye.

### Q6

> kodlardaki dbdeki açıklamaları arttırıp türkçe yapalım

- Plan: rewrite comments and docstrings only; prove with AST / comment-stripped SQL comparison that no code changed.
- Evidence: `python -m tools.check_comments_only` (80 files, no code change), 128 tests pass.

### Q7

> bize en iyisinden bir flutter arayüz yap tüm pc android mobil ne varsa kullanalım

- Plan: `app/` folder; Windows, Android and web built here, iOS/macOS/Linux folders generated (cannot be built on Windows).
- Evidence: `flutter analyze` clean, 11 widget tests, live end-to-end test; web, APK and Windows release built with `app/tool/build_all.ps1`; screens checked by eye in web (light and dark), Windows exe started and connected to the API.
- Not verified: real phone (camera, GPS), iOS, macOS, Linux.

### Q8

> işler bitince dbde sahte veri bırakma

- Plan: test only on a temporary database, then recreate `data/destekol.db` with reference rows only.
- Evidence: row counts after: 8 migrations, 6 categories, 1 point rule, every other table empty.

### Q9

> kullanıcıdaki onay bilgileri ayrı bir tabloya taşımak daha mantıklı olmazmı

- Analysis: worth it; 7 identity columns (incl. `tc_hash`) are NULL for most users and a rejected application is overwritten. Proposal: `identity_applications` (1:N, history, reviewer) and `user_verifications(user_id, channel, target, verified_at)`. API output stays the same. User approved (2026-12-01).
- Change: migrations 0001, 0006, 0007 edited in place (no live database existed), `v_users` view, `api/repositories/verifications.py`; 21 tables, 6 views, 23 triggers.
- Evidence: 131 tests (3 new), Flutter live test, `docs/tablolar.pdf` redrawn.

### Q10

> tüm projeyi organizasyondaki destekol altına direkt destekol olarak yükleyebilirmiyiz

- Checked: org `DestekOl`, member with repo creation right; `DestekOl/destekol` does not exist, `DestekOl/destekol.com.tr` is empty and public. User: decide later. `DestekOl/destekol.com.tr` asked about on 2026-12-01: read-only for this account, owner TayyipCitil must grant write.

### Q11

> sunucu adresi herkesin ayarlarında gözükürse saçma

- Change: shown only in debug builds or with `--dart-define=DEV_SETTINGS=true`; a saved address is ignored otherwise.
- Evidence: the text is absent from the release web bundle, analyze clean, 11 widget tests pass.

### Q12

> destekol organizasyonuna yükleyip githubın kendi server aracı varsa oradan server açsak ve domaini bağlasak

- Findings: GitHub Pages serves static files only (web app yes, FastAPI no) and needs a public repo on the free org plan; the API needs its own host. `destekol.com.tr` DNS currently answers SERVFAIL. Waiting for the user's choice.

### Q13

> ozaman sunucuyu kendi bilgisayarımızdan yayınlayıp cloudflare tunnel ile domaine yönelendirsek indir ve hostla bir yapı kursak lokalde

- Change: the API serves the built web app; `deploy/` (start, autostart, env template, guide), `tools/backup.py`.
- Cause of a bug found on the way: PowerShell `-match` with `[A-Z]` misses `I` under Turkish culture; `-cmatch` used.
- Evidence: through a temporary trycloudflare.com address `/`, `/api/v1/health` and `main.dart.js` answered 200, `/docs` 404, registration worked, a spoofed X-Forwarded-For was not recorded; both processes stop with the script; 132 tests. Test data removed.
- Left to the user: Cloudflare account, name servers of destekol.com.tr, tunnel token, SMTP.

- Q10 update (2026-12-01): `DestekOl/destekol` is private and holds the code. Members have read; write for the team must be granted by the organization owner.

### Q14

> db nin belgesini yatay yap son haliyle parça parça değil tek olsun

- Change: `tools/draw_tables.py` never splits a table; pages are A4 landscape and a table that does not fit gets its own wider page (users 502mm, listings 710mm, requests 307mm, reports 342mm).
- Evidence: `docs/tablolar.pdf` regenerated from the current schema, 17 pages, each table drawn once and whole.

### Q15

> varlık ilişki diyagramı bizim bildiğimiz tarzda değil onu düzelterek çiz

- Change: new `tools/draw_er.py` draws Chen notation (entity rectangle, attribute oval, relationship diamond, weak entity and identifying relationship doubled, PK underlined, derived attribute dashed, cardinalities on the lines); 6 A3 landscape pages at the start of the PDF.
- Evidence: coverage check asserts every table is drawn, every FK is a relationship and every entity has its attributes on exactly one page; layout check reports no overlaps; pages inspected as images.
