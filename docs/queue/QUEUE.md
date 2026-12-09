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
| [Q10](#q10) | Publish the whole project to the organization as `destekol` | verified | 2026-12-01 |
| [Q11](#q11) | Hide the server address from normal users | verified | 2026-12-01 |
| [Q12](#q12) | Host on GitHub and attach the domain | closed (superseded by Q13) | 2026-12-01 |
| [Q13](#q13) | Host on the own computer through Cloudflare Tunnel | verified | 2026-12-01 |
| [Q16](#q16) | More icons in the category icon picker | verified | 2026-12-05 |
| [Q17](#q17) | Quantity stepper value editable by typing | verified | 2026-12-05 |
| [Q18](#q18) | Item condition optional, enabled per category | verified | 2026-12-05 |
| [Q19](#q19) | Own public profile shows "user not found" | verified | 2026-12-05 |
| [Q20](#q20) | Profile picture upload | done | 2026-12-05 |
| [Q21](#q21) | Remove the "coming soon" chips (scholarship, sapling) | verified | 2026-12-05 |
| [Q22](#q22) | Listing photos missing in the installed Android web app | closed by user (2026-12-09), cause not confirmed | 2026-12-05 |
| [Q23](#q23) | "Unlimited" option in the quantity setting | done | 2026-12-05 |
| [Q24](#q24) | Scheduled self-update of the server from GitHub | closed by user (2026-12-09) | 2026-12-05 |
| [Q25](#q25) | Local-only maintenance panel (roles, update, backups) | closed by user (2026-12-09) | 2026-12-05 |
| [Q26](#q26) | Diagnostics and error reporting on the server | closed by user (2026-12-09) | 2026-12-05 |
| [Q27](#q27) | Ship the built web app in the repository | verified | 2026-12-06 |
| [Q28](#q28) | Navigation icon micro-animations | done | 2026-12-06 |
| [Q30](#q30) | Admin-editable weekly limits per account type and action | done | 2026-12-09 |
| [Q31](#q31) | Admins can grant/revoke admin role in the app | done | 2026-12-09 |
| [Q32](#q32) | Admin badge | done | 2026-12-09 |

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

- Closed (2026-12-09): code lives in `DestekOl/destekol` (remote `origin`, main tracks it). User:

> Hepsi sorunsuz kapat commitle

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

### Q16

> daha fazla simge eklenmeli

- Scope: admin category dialog icon picker (currently 10 icons). Add more icons covering likely donation categories.
- Change: app/lib/core/icons.dart: 20 new names added to the name->IconData map (sports, stationery, kitchen, cleaning, tools, music, flower, bag, phone, bed, heart, gift, car, baby, wheelchair, bike, tv, camera, game, palette); categoryIcons now lists 31 icons (existing 10 + footprints + new). Existing names untouched. The picker in catalog_tabs.dart is already a Wrap, so it wraps cleanly; backend only limits icon to max_length=40 (api/schemas/listings.py), no name allowlist, so no API change or test needed.
- Evidence: python -m pytest -q: 132 passed; all Icons.*_rounded names are standard Material icons; `flutter analyze` (Flutter 3.35.4 reinstalled at C:/MyProjects/flutter): no issues

### Q17

> sayı tıklanıp değiştirilebilmeli

- Scope: the -/+ quantity stepper on listing forms; tapping the number must allow typing a value (within the allowed range).
- Change: app/lib/features/listings/listing_page.dart: QuantityField (shared by the request sheet and listing form) is now stateful; the number is a compact centered TextField (digits only, max 4 chars, same headlineSmall style). In-range values apply immediately; on submit/focus loss/tap outside the value is clamped to [min, max], empty reverts to the last valid value; -/+ keep working and refresh the field text. No new strings needed. New test app/test/quantity_field_test.dart (4 cases: typing then -/+, clamp to max, empty/0 revert/clamp to min, letters filtered).
- Evidence: flutter analyze: No issues found; flutter test quantity_field_test.dart + app_test.dart: 15 passed (live_api_test.dart needs a running server, not run); python -m pytest -q: 132 passed.

### Q18

> durum hepsi için geçerli değil o da ek seçenek olmalı en azından seçilen kategori için

- Scope: item condition ("Durumu: Yeni") is not meaningful for every category (e.g. sapling, food). Make it optional and controlled per category (category flag in the admin dialog, like "Bozulabilir"); hide the field on forms and detail pages when the category does not use it.

- Change: new `categories.uses_condition` flag (migration `0009_category_condition.sql`: ALTER ADD COLUMN default 1, FOOD set to 0, `v_listings` recreated with the column; no table rebuild needed because `listings.condition` was already nullable). API: `CategoryIn/Out.uses_condition`, `/meta` carries it; for a category with the flag off, a submitted `condition` is ignored and stored as NULL on create and update (ignore, not 422, same as the earlier perishable behaviour); condition stays optional where used. App: switch in the category dialog, `Category.usesCondition`, condition selector hidden in the listing form (value not sent), detail page already hides the row when null. `db/schema.sql`, `docs/openapi.json`, `docs/DATABASE.md`, `docs/API.md` updated.
- Evidence: new tests `test_condition_follows_the_category_flag` and `test_condition_flag_migration_keeps_existing_data` (failed first); `python -m pytest -q` 134 passed; `flutter analyze` no issues; `flutter test app_test.dart quantity_field_test.dart` 15 passed.
- Not verified: the form change was not exercised in a running UI; the live DB was not migrated here (applies on next API start).

### Q19

> herkese açık profile profilime girince kullanıcı bulunamadı diyor

- Bug: opening the public profile view of the signed-in user's own account shows "Kullanıcı bulunamadı". Find the root cause (client route/id or API lookup) with a failing test first.
- Cause: `trust.profile` returned 404 `user.not_found` for every ADMIN account (admin profiles are hidden from the public on purpose), and the endpoint did not look at who was asking. The app's profile page links to `/user/<me.id>` for everyone, so an admin opening their own public profile hit the 404. The client route and id were correct; other users' profiles were unaffected.
- Change: `GET /users/{id}/profile` now takes the optional viewer (`ViewerDep`) and `trust.profile(ctx, user_id, viewer)` hides an admin profile only from anyone but the owner. Anonymous and other users still get 404 for admin profiles. `docs/openapi.json` regenerated (the profile route now declares the optional bearer key). No app change needed.
- Evidence: new test `test_admin_can_open_own_public_profile_but_not_others` failed first (404), now passes; `python -m pytest -q` 135 passed; `flutter analyze` no issues; `flutter test app_test.dart quantity_field_test.dart` 15 passed. End to end on a temp seeded DB: admin id 1 gives anon 404 / admin 200, user id 2 gives 200 / 200; server stopped.
- Not verified: the in-app screen was not opened in a running UI.

### Q20

> profil resmi eklemede yok

- Feature: users cannot add a profile picture. Needs upload endpoint + storage, profile edit UI and display on profile/listing cards.
- Change: migration `0010_user_avatar.sql` adds nullable `users.avatar_path` and recreates `v_listings` with `owner_avatar_path` (`v_users` picks the column up through `u.*`). `photos.store` is the shared validate-and-write helper (size, magic bytes, random name) now used by listing photos and avatars (`avatars/<user_id>-<random>.<ext>`). New `POST /auth/me/avatar` (multipart `avatar`) and `DELETE /auth/me/avatar`, audit `user.avatar_changed` / `user.avatar_removed`; old file removed on replace/delete and on account deletion. `avatar_url` added to `MeOut`, public profile user and listing owner. App: `Avatar` widget shows the network image with initials fallback; avatar pick/take/remove in the edit-profile panel (shared `pickPhotoBytes` helper, same `ApiClient.upload`); shown on own profile, public profile, listing detail owner card and listing card owner row. Schema dump, openapi, DATABASE.md and API.md updated.
- Evidence: new `tests/api/test_avatar.py` (8 tests) and `test_avatar_migration_keeps_existing_data_and_exposes_the_column` failed first, now pass; existing migration-count assertions in `tests/db/test_schema.py` bumped for 0010. `python -m pytest -q` 144 passed; `flutter analyze` no issues; `flutter test app_test.dart quantity_field_test.dart` 15 passed. End to end on a temp seeded DB: upload 200, `/uploads/avatars/...` 200, avatar visible on public profile and listing feed owners, delete clears it and the file returns 404; server stopped.
- Not verified: the Flutter avatar UI (picker, edit panel, cards) was not opened in a running app; image picker on a real device untested.

### Q21

> burası hem yarım hemde kaldıralım kategori ekleme yerinden gerekirse eklenir zaten

- Change: `UPCOMING` removed from `api/config/catalog.py` and `/meta`; `Meta.upcoming`, the disabled chips in `discover_page.dart` and the `S.about` string removed from the app; meta test and README line updated. Such topics are added as normal categories from the admin panel when needed.
- Evidence: `python -m pytest` 132 passed; grep finds no remaining reference. `flutter analyze` (Flutter 3.35.4 reinstalled): no issues.

### Q22

> chromedan android tele uygulama olarak yükleyince ilan resimleri çıkmıyormuş

- Bug: when the web app is installed from Chrome on Android (PWA), listing photos do not load. Reproduce first (installed-PWA context, service worker cache, `/uploads/...` URL base, image renderer on web), then fix the root cause.
- Cause: not confirmed (hypothesis). Not reproducible: in mobile-Chrome emulation the web build loads `/uploads/...` fine, locally and on the live site, first visit and reload, with the service worker active. The app builds the URL as `Uri.base.origin + /uploads/...` (same origin as the page, so no CORS needed); the service worker passes `/uploads` through. Only defect found in the live path: `/uploads` responses carry CORS headers only when the request has an `Origin` header (CORSMiddleware, `vary: Origin`), and Cloudflare serves its cached copy (`cf-cache-status: HIT`, no `access-control-allow-origin`) regardless of Origin. A page whose origin differs from the API origin (e.g. other host name) then cannot read the image through the CanvasKit `fetch` (confirmed with a cross-origin `fetch` from another site: `Failed to fetch`), while `<img>` and same-origin use still work.
- Change: `api/main.py`: `/uploads` is served by `UploadFiles`, which always adds `Access-Control-Allow-Origin: *` and `Cross-Origin-Resource-Policy: cross-origin` (photos are public, no cookies). Applies to listing photos and avatars (Q20).
- Evidence: `tests/api/test_listings.py::test_uploads_are_readable_from_any_origin` (with and without `Origin`); `python -m pytest -q` 145 passed; `flutter analyze` no issues; app_test + quantity_field_test pass; headless Chromium: cross-origin `fetch` of an upload from another origin returns 200 with the fix (was `Failed to fetch` on the live site).
- Not verified: a real Android install. After the next deploy, remove the installed app, open the site in Chrome, reinstall, and check the photo (Chrome menu > Site settings > clear data for destekol.com.tr first, to drop the old service worker/cache). If photos are still missing, note the address shown in the app's address (chrome://inspect on the phone, Network tab, `/uploads` request status) and reopen Q22.

- Hypothesis (2026-12-05, not confirmed): production is nginx + Cloudflare on Ubuntu. nginx default `client_max_body_size` is 1 MB while the app allows 3 MB; phone camera photos are usually larger, so uploads from the phone may get 413 and never be stored (desktop tests used small images). Also check whether nginx proxies `/uploads` to the API or serves a different folder. Need the nginx site config and `ls /var/www/destekol/data/uploads/listings`.

- Update (2026-12-05): nginx hypothesis ruled out. `/etc/nginx/sites-enabled/` holds only the stock default site (port 80, root /var/www/html, no proxy, no destekol block), so nginx is not in front of the API; Cloudflare tunnel most likely points straight at uvicorn. Next evidence needed: cloudflared ingress config, the API service unit/logs for photo upload requests from the phone, and the uploads folder listing.

- Closed by user (2026-12-09), no new evidence; the CORS fix and Q26 reports stay in place. If photos go missing again, open a new item and start from `client-errors.log` / `python -m tools.diagnose`. User:

> Hepsi sorunsuz kapat commitle

### Q23

> sınırsız adet ayarlamada olsun

- Feature: the quantity setting (QuantityField on the listing form) gets an "unlimited" choice, e.g. for a donor who keeps giving (bread, food bank). Needs an API/DB representation (e.g. NULL or a flag via a new migration, never by editing 000x files), stock/request logic that never runs out, and "Sınırsız" shown instead of "21 / 21 adet". Decision (user, 2026-12-05): OFFER listings only; NEED listings keep a fixed quantity.
- Change: `db/migrations/0011_unlimited_quantity.sql`: `listings.unlimited` flag (CHECK: only OFFER); unlimited rows keep `total_quantity = remaining_quantity = 100` (the per-request maximum, so the existing stock guards still work); `trg_stock_reserve`/`trg_stock_release` recreated to skip unlimited listings (so no EXHAUSTED/COMPLETED for stock); `v_stock_drift` recreated to ignore them; `v_listings` (`l.*`) carries the column unchanged. API: `ListingIn.unlimited`, `ListingOut.unlimited`, NEED+unlimited -> 422 `listing.unlimited_offer_only`, PATCH quantity ignored on unlimited. App: "Sınırsız" switch on the new-OFFER form (stepper hidden when on), `Listing.unlimited`, `S.stock(..., unlimited:)` used by card and detail; request sheet unchanged (bounded by 100). Docs: schema.sql, openapi.json, DATABASE.md, API.md.
- Evidence: new tests in `tests/api/test_requests.py`, `tests/api/test_listings.py`, `tests/db/test_schema.py` (migration from 0010 with data); failed first, now `python -m pytest -q` 149 passed; `flutter analyze` no issues; app_test + quantity_field_test pass (16).
- Not verified: the switch UI on the form was not exercised in a widget/browser test (form page is private, needs auth state); not run against the live DB (0011 applies on next API start); no admin-list-specific stock display exists in the app (only card and detail show quantity).

### Q24

> sunucunun github deposundan kendi oto ayarlanan tarih ve saatlerde güncelleyebileceği bir sistem lazım

- Feature: the self-hosted server (deploy/start.ps1 on the own PC) pulls `DestekOl/destekol` (private, origin) on a configurable schedule, and only when there is a new commit on the release branch: backup DB, pull, install deps, run tests, rebuild web, restart API (migrations apply on start), health check, roll back to the previous commit + backup on failure; log each run. Schedule and branch live in deploy config, not code.
- Also (user, 2026-12-05): a manual path: "check for update" shows whether a newer commit exists (and what changed), then "update now" runs the same safe pipeline on demand.
- Context (user, 2026-12-05): production actually runs on a teammate's Ubuntu 24.04 server (i3-8100T, 8 GB), app at `/var/www/destekol` with a `.venv`; not the Windows `deploy/start.ps1` setup. Design for Linux: systemd service + systemd timer, update script in bash/python, panel bound to 127.0.0.1 (reach it via SSH tunnel). Find out how it is served (nginx? Cloudflare tunnel? uvicorn unit) before designing; this may also matter for Q22.
- Open for the user: schedule (e.g. nightly 04:00), which branch/tag counts as release, and read-only access for the server (deploy key or fine-grained token, set by the user).
- Change: `tools/updater.py` (`check`/`apply`/`history`/`status`, also as Python functions for Q25): OS file lock, DB+photo backup via `tools/backup.py`, `git merge --ff-only`, pip only when `requirements*.txt` changed, `pytest -q` (RUN_TESTS), web per WEB_BUILD, restart via SERVICE_RESTART_CMD, health check with retries; on failure `git reset --hard` to the recorded commit, old deps/web back, DB restored from the backup only if `db/migrations/` changed and the API was already restarted on the new code (migrations run on start), then restart + health again; refuses a dirty checkout or a diverged branch; JSON record per run in `data/live/updates/history.jsonl` + `update.log`. All settings in `deploy/update.env` (template `deploy/update.env.example`, real file gitignored; user-visible texts in `MESSAGES`). `deploy/linux/`: `destekol-update.service` (oneshot), `destekol-update.timer` (OnCalendar filled from SCHEDULE by the installer), optional `destekol-api.service` template, idempotent `install.sh` (units, sudoers only for `systemctl restart <SERVICE_NAME>`, enables timer), Turkish `README.md` (deploy key, update.env, manual check/apply, schedule, logs, rollback rule, web release).
- Decision (web): Flutter is assumed absent on the server and no built web is committed. `WEB_BUILD=auto` builds only when `app/` changed and `flutter` exists; otherwise the deployed `app/build/web` stays and the run records a warning. Web changes are released by building locally and copying (`tar` + `scp`, steps in `deploy/linux/README.md`); a GitHub Actions artifact can replace that later.
- Evidence: `tests/tools/test_updater.py` (temp bare repo + clone, stubbed restart, local health server, no network): 10 passed (check up-to-date/ahead + CLI exit 0/10, no-op, success path, failing tests roll back without restart, failing health after a new migration restores DB and restarts twice, failing health without migration keeps DB, lock -> busy, dirty checkout refused, WEB_BUILD auto without flutter warns and keeps old web, always without flutter rolls back). `python -m pytest -q` 171 passed. `bash -n deploy/linux/install.sh` OK; template rendering checked in Git Bash with `&`, `|` and spaces in values.
- Not verified: a real run on the Ubuntu server (systemd units, sudoers, `systemd-analyze calendar`, deploy key fetch, real restart/health). The user must: add a read-only deploy key and switch `origin` to SSH, `pip install -r requirements-dev.txt`, copy and fill `deploy/update.env` (SERVICE_NAME, API_PORT/HEALTH_URL, DATABASE_PATH/UPLOAD_DIR must match the API), run `sudo bash deploy/linux/install.sh`, then `python -m tools.updater check` and `apply`.

- Closed by user (2026-12-09); the run on the real server (deploy key, `update.env`, `install.sh`) was not observed here. User:

> Hepsi sorunsuz kapat commitle

### Q25

> mini local sunucu için ağa çıkmayan yetkilendirme update bakım panelide lazım kodla admin vermek profesyonel değil

- Feature: a small maintenance panel served only on the server machine (bound to 127.0.0.1 on its own port, never routed through the Cloudflare tunnel, rejects forwarded/remote requests) with its own local sign-in. Pages: grant/revoke ADMIN by searching users (replaces `tools/make_admin.py` as the normal way; audit logged), Q24 update check + update now + schedule settings + run history, backups (list, take now, restore with confirmation), service status and recent logs.
- Context (user, 2026-12-05): production actually runs on a teammate's Ubuntu 24.04 server (i3-8100T, 8 GB), app at `/var/www/destekol` with a `.venv`; not the Windows `deploy/start.ps1` setup. Design for Linux: systemd service + systemd timer, update script in bash/python, panel bound to 127.0.0.1 (reach it via SSH tunnel). Find out how it is served (nginx? Cloudflare tunnel? uvicorn unit) before designing; this may also matter for Q22.
- Depends on Q24 (update pipeline). Security: no endpoint of the panel exists on the public API app; tests must prove remote/forwarded requests are refused.
- Change: new package `maintenance/` (own FastAPI app, `python -m maintenance`, binds `MAINTENANCE_HOST`/`MAINTENANCE_PORT` from `deploy/update.env`, default 127.0.0.1:8091, refuses to start on a non-loopback host; uvicorn `proxy_headers=False`). `guard.py`: pure ASGI middleware refusing non-loopback peers, any `X-Forwarded-*`/`Forwarded`/`CF-Connecting-IP`/`CF-Ray`/`CF-Visitor`/`X-Real-IP`/`True-Client-IP`/`Via` header, and non-loopback `Host`. `auth.py`: panel password via `python -m maintenance set-password` (existing scrypt hash in `<STATE_DIR>/maintenance.pass`, 0600 on Linux, no default; until set the panel shows only instructions), in-memory sessions (HttpOnly, SameSite=Strict cookie, idle timeout, id rotated on login), CSRF token on every POST (403 otherwise), login limited by existing `FailureLimiter` (429). Pages (plain string HTML, no Jinja2 dependency; Turkish texts in `maintenance/texts.py`): users/roles (search, confirm page, grant/revoke ADMIN, last active admin protected, audit rows `user.role_granted`/`user.role_revoked` with `actor_id` NULL and detail actor `maintenance-panel`, since the schema allows a system actor), update (calls `updater.status/check/apply/history`, apply in a background thread, auto-refresh with log tail while running, double start refused), backups (list, take now, RESTORE implemented: typed backup name, lock shared with the updater, fresh safety backup first, DB restored via SQLite backup API, API restarted with `SERVICE_RESTART_CMD`, health check; photo files are not touched), status (`diagnose.collect/render` plus tails of server/error/client-errors logs). `deploy/linux/destekol-maintenance.service`, `install.sh` installs/enables it when `INSTALL_MAINTENANCE=1` (default), `update.env.example` keys, Turkish docs in `deploy/linux/README.md` (password, `ssh -L 8091:127.0.0.1:8091 destekol@<server>`), pointers in `README.md` and `deploy/README.md`; `tools/make_admin.py` unchanged (rescue path).
- Evidence: `tests/maintenance/test_panel.py` (23 tests): remote client and foreign Host refused, each forwarding header refused even from loopback, unauthenticated redirect, no-password instructions, wrong password rate-limited (even correct password locked), cookie flags and idle timeout, CSRF missing/wrong -> 403, grant/revoke with audit rows, confirmation field required, last admin kept, update page with stubbed updater (check/apply/history) and no double start, status page renders diagnose and escaped logs, backup + restore (wrong typed name does nothing, safety backup taken, DB content restored), unknown backup names 404, public API app has no panel routes, non-loopback bind refused, password file holds only a hash. `python -m pytest -q` 194 passed (171 + 23). `bash -n deploy/linux/install.sh` OK. Live run on a temp DB: `GET /login` 200 on 127.0.0.1:8099, with `X-Forwarded-For` 403, with `CF-Ray` 403, `/users` unauthenticated 303; `MAINTENANCE_HOST=0.0.0.0` exits with an error; server stopped afterwards.
- Not verified: on the real Ubuntu server (systemd unit install, `ssh -L` access from the user's machine, 0600 mode on Linux, real restart/health during a restore, a real `apply` from the panel); browser look of the pages was not checked visually; the panel keeps old code after an update until `sudo systemctl restart destekol-maintenance`; backup names have one-second resolution, so a restore started within the same second as the last backup fails safely (nothing restored) and can be retried.

- Closed by user (2026-12-09); systemd unit/`ssh -L` use on the real server not observed here. User:

> Hepsi sorunsuz kapat commitle

### Q26

> sen raporlama yapısını vb kur githuba commitleyelim o yeni sürümü nasıl çekecekse çeksin oradan devam ederiz herşeyi bitir commitle

- Feature: reporting so production problems (Q22 first) can be diagnosed from the server: rotating server logs of requests/errors including upload attempts (size, content type, status, user agent), a client error report endpoint fed by the app (Flutter errors and failed image loads with URL), and `tools/diagnose.py` printing a report (version/commit, migrations, upload counts, recent errors, disk).
- Then (user): finish Q23-Q26, commit and push to `origin` (DestekOl/destekol); the server pulls the new version itself and Q22 continues with the reports. Q22 stays open on purpose: the push is the tool to close it.
- Change: server: `api/core/logs.py` (rotating `server.log`, `error.log` WARNING+, `client-errors.log` JSON lines, plus stdout; `LOG_DIR` setting, default `<database dir>/logs`; ASGI request-line middleware with method/path/status/ms/bytes/ip/UA, `clen`+`ctype` and error detail for multipart and `/uploads`; 5xx and unhandled exceptions ERROR, upload/`/uploads` 4xx WARNING; no query strings, headers, bodies or file contents; address is `scope.client`, i.e. the same uvicorn `--proxy-headers` result `deps.py` uses, `CF-Connecting-IP`/raw XFF not read); `POST /api/v1/client-errors` (`api/routers/diagnostics.py`, `api/schemas/diagnostics.py`, 204, optional token -> user id, invalid token ignored, 16 KB body cap via `BodyLimitMiddleware` 413, field caps 422, per-IP `FailureLimiter` 20/min -> 429); `tools/diagnose.py` (`collect/render`, `--json`, `--tail`; version, git commit/branch/dirty, Python, paths, applied/pending migrations, listing photos vs files on disk with first 20 missing, avatars, upload size, disk free, tails of error/client-error logs; read-only DB). App: `lib/core/error_reporter.dart` (+ `display_mode_web.dart`/`display_mode_stub.dart` via `dart:js_interop`, no new dependency) hooks `FlutterError.onError`/`PlatformDispatcher.onError`, network failures in `ApiClient._run`, and the `Image.network` error builders for avatars and listing photos in `widgets/common.dart`; once per key per session, max 30, queued 1/s, query stripped, never throws; reports `display_mode` standalone/browser. Docs: `deploy/README.md` "Sorun giderme / Raporlar" (Q22 commands), `docs/API.md` row, `docs/openapi.json` and `db/schema.sql` regenerated (schema diff is mostly from other queue items' migrations 0009-0011).
- Evidence: `tests/api/test_reports.py` (12 tests: request line fields, no secrets/query/file content in logs, upload WARNING with clen/ctype, missing `/uploads` file WARNING, unhandled exception ERROR with trace, client error accepted as JSON line, user id from valid token only, unknown kind/oversized field/body rejected, rate limited per IP, no log-line forging, diagnose counts/missing files/migrations/JSON, diagnose with no DB/logs); `tests/api/test_accounts.py` public-route list gained `POST /client-errors`; `python -m pytest -q` 171 passed (with the other items' work in the tree); `flutter analyze` no issues; `flutter test test/app_test.dart test/quantity_field_test.dart test/error_reporter_test.dart` pass; `python -m tools.diagnose` runs on the dev data.
- Not verified: the `dart:js_interop` web branch was analyzed but not run in a browser (no web build/serve done); real Android install and real production log paths/service name (`journalctl -u destekol` name is a guess); log rotation under load. Q22 stays open: deploy, reproduce on the phone, then read `client-errors.log` / `tools.diagnose`.

- Closed by user (2026-12-09); production log paths not observed here. User:

> Hepsi sorunsuz kapat commitle

### Q27

> derlede ekle işte

- Decision (user): the built web app is committed so the server gets it with `git pull` (no Flutter on the server). Built into a committed `web_dist/`, API serves it by default, updater stops building web (WEB_BUILD=never default).
- Change: `web_dist/` (33 MB, built by new `app/tool/build_web.ps1`) committed; `settings.web_dir` default and updater `WEB_DIR` now `web_dist`, `WEB_BUILD` default `never`; `deploy/linux/README.md` web section rewritten (build, commit, push; server gets it on the next update).
- Evidence: API with default settings serves `/` 200, `/main.dart.js` 200, `/api/v1/health` 200 from web_dist; `python -m pytest -q` 194 passed.

### Q28

> bazen tıklama veya sayfa açılışında pusula imleci dönüp yerine gelsin , ilanlarım kutusunun kapağı zıplayıp insin , bildirim çanı bildirim varsa sallansın

- Feature: navigation (sidebar/rail/bottom bar) icon animations: Keşfet compass needle spins and settles back on tap / page open; İlanlarım box lid hops up and lands on tap / page open; Bildirimler bell shakes when there are unread notifications (on arrival of new ones and occasionally, not constantly). Respect reduced motion (MediaQuery.disableAnimations).

- Change: new `app/lib/widgets/nav_icons.dart` (`CompassIcon`: static ring + spinning needle, `BoxIcon`: body + hopping/tilting lid, both custom-painted to match the Material explore/inventory_2 glyphs at rest; `BellIcon`: damped swing around the top pivot on the real glyph, on unread increase and every 25 s while unread > 0, timer cancelled at 0); wired into sidebar, rail and bottom bar in `app_shell.dart` (tap counter + page-open trigger) and the phone `InboxButton`; durations/angles/interval in `AppConfig.nav*`; nothing plays when `MediaQuery.disableAnimations`; each plays once per trigger. Compass does 1 full turn with elastic settle (a half-turn count would not return to rest). `web_dist/` rebuilt.
- Evidence: `flutter analyze` no issues; `flutter test test/app_test.dart test/quantity_field_test.dart test/error_reporter_test.dart test/nav_icons_test.dart` all pass (new tests: same size at rest, tap/open starts and settles, bell idle at 0 and swings at >0 and on increase, reduced motion). Headless Playwright on the rebuilt bundle (temp demo DB, removed): `docs/queue/evidence/2026-12-06/desktop_compass_tap.png`, `desktop_box_tap.png`, `desktop_bell_login.png`, `desktop_full.png`, `mobile_box_tap.png`, `mobile_compass_tap.png` (rest frame first, then mid-animation frames).
- Not verified: feel on a real phone; compass needle is a small shape so the spin is subtle at 24 px (headless screenshots are slow, mid-spin frames are coarse).

### Q29

> bizim readme güncelmi tablolar vb ona bak birde son halinin diyagram pdfini fln güncelleyip tekrar ver

- Check: README against the current tree (counts of tables, views, triggers, endpoints, tests; folder map; document list) and regenerate `docs/tablolar.pdf` from the current schema (0009-0011 added `categories.uses_condition`, `users.avatar_path`, `listings.unlimited`).
- Change: README counts updated (68 endpoints, 194 tests, 32 widget tests), folder map gained `maintenance/`, `web_dist/`, `deploy/linux/`, `tests/maintenance`, `tests/tools`; documents table gained `deploy/linux/README.md`; feature list gained avatar, unlimited offers, per-category condition, server update/panel/reports. Table, view and trigger counts (21, 6, 23) were already right. `tools/draw_tables.py` stopped on the new columns: meanings for `users.avatar_path` and `listings.unlimited` added; PDF regenerated.
- Evidence: fresh migrated DB has 21 tables, 6 views, 23 triggers; OpenAPI 68 operations; `python -m pytest -q` 220 passed after rebasing on the teammate's UX commits (README also lists `docs/ux/` and `tests/ux`); `flutter test` (4 files) 32 passed; PDF 17 pages, new columns appear in both the E/R pages and the tables (checked as images).

### Q30

> Bro destekol da biz haftalık talep  limitleri için yönetici arayüzüne ayarlama ekleyelim kullanıcı tipine kurumsal  , kişisel , bağış , isteme , ayrıca bir yönetici diğer yöneticiyi atayabilmeli , yönetici rozeti eklenmeli

- Feature: weekly limits are no longer fixed in settings (`weekly_quota_basic` 3 / `weekly_quota_identity` 6, one shared counter for NEED listings + requests). Admins edit them in the in-app admin screen as a matrix: account type (Kişisel = INDIVIDUAL, Kurumsal = ORGANIZATION) x action (Bağış = OFFER listings, İsteme = NEED listings + donation requests). Assumption (stated to user): identity-verified bonus is kept as an admin-editable extra; current values become the seed defaults so behaviour does not change on migration. Changes are audited.
- Update (user, 2026-12-09, "Bağış verme sınırsızda olabilir"): every cell can be explicitly unlimited (NULL = unlimited, 0 = blocked, never overloaded); DONATION seeds are unlimited for both account types; admin UI has a "Sınırsız" switch per cell; `GET /quota` and the app handle unlimited (no counter, "Haftalık isteme hakkı: sınırsız").
- Change: migration `0012_quota_limits.sql`: `quota_limits(account_type, action, weekly_limit)` (INDIVIDUAL/ORGANIZATION x DONATION/REQUEST, `weekly_limit` NULL unlimited, 0..1000), single-row `quota_identity_bonus` (seed 3), `quota_uses.reason` widened with `OFFER_LISTING` (table rebuilt, rows kept). Seeds: REQUEST 3 for both types (+3 with identity, same as before), DONATION NULL (OFFER listings were unlimited before, behaviour unchanged). The `weekly_quota_basic/identity` settings are gone. `api/services/quota.py`: per-action `usage/consume` (reason maps to action: OFFER_LISTING = DONATION; NEED_LISTING and REQUEST = REQUEST), bonus added only to numeric limits, unlimited still records uses so a later limit counts history, errors `quota.exceeded` (REQUEST) / `quota.donation_exceeded`; `listings.create` now consumes for OFFER too. `GET /quota` returns `{donation, request}` each `used/limit/remaining/unlimited/window_days/next_slot_at`; `/meta` rules carry `weekly_quota` matrix and `quota_identity_bonus`. Admin: `GET/PUT /admin/quota-limits` (admin-only, 0..1000 or null, duplicate cells and unknown values 422, audit `quota.limits_changed` with from/to per changed cell, none when nothing changed). App: new "Limitler" tab (`features/admin/limits_tab.dart`: 2x2 matrix with number + "Sınırsız" switch per cell, bonus field, validation), "İlanlarım" quota text now per action (request line always, donation line only when limited), texts in `strings.dart`. `db/schema.sql`, `docs/openapi.json` (71 operations), `docs/API.md`, README counts (23 tables, 71 endpoints, 229 + 36 tests), `tools/draw_tables.py`/`draw_er.py` (new tables) and `docs/tablolar.html/pdf` regenerated.
- Evidence: `tests/api/test_quota_roles.py` (seed + `/meta`, admin-only and validation, per-action enforcement with audit and no-op update, 0 blocks / null unlimited / history counted when a limit returns, identity bonus on numbers only), `tests/db/test_schema.py` migration test (old `quota_uses` rows kept, new reason, CHECKs, seed); updated old quota tests. `python -m pytest -q` 229 passed (220 + 9); `flutter analyze` no issues; `flutter test` (5 files) 36 passed (new `test/admin_limits_test.dart`: matrix, unlimited switch, null/number payload, range validation, `Quota` unlimited). Headless Playwright on rebuilt `web_dist` against a temp demo DB (deleted): `docs/queue/evidence/2026-12-09/q30-admin-limits-default.png`, `q30-admin-limits-edited.png`, `q30-admin-limits-saved.png`, `q30-mobile-mine-quota.png`.
- Not verified: migration on the real production DB (tested on a migrated old schema only); default DONATION is unlimited so `max_open_listings` (15) remains the only effective cap on offers until an admin sets a number; no live API test run (needs server).

### Q31

> (same message)

- Feature: an admin can grant ADMIN to another user and revoke it from the in-app admin screen (not only the local maintenance panel / `tools/make_admin.py`). Confirmation step, audit rows (`user.role_granted` / `user.role_revoked` with the acting admin), last active admin cannot be removed, admin cannot lock themselves out.
- Change: `POST /admin/users/{id}/role` (`{"role": "ADMIN"|"USER"}`, admin-only). Rule lives once in `api/services/roles.py::change` (active account only, last active admin kept, audit `user.role_granted`/`user.role_revoked`); `maintenance/users.set_role` now calls it (actor NULL + `actor: maintenance-panel` detail, unchanged behaviour), the API passes `actor_id` = acting admin. Assumption: an admin cannot revoke their own role in the app (`user.role_self_revoke`, 409) so nobody locks themselves out; the shared last-admin rule still covers other paths. App: Users tab got "Yönetici yap" / "Yöneticiliği kaldır" buttons with a confirm dialog (hidden for the signed-in admin, grant hidden for suspended accounts) and the badge on admin rows.
- Evidence: `tests/api/test_quota_roles.py` (grant/revoke with audit `actor_id`, new admin gets in and can demote the old one, non-admin 403, self-revoke 409, suspended target 409, unknown user 404, no-op grant adds no audit row, shared rule raises `last_admin`); `tests/maintenance` (23) still pass unchanged against the shared logic. Screenshots: `q31-admin-users.png`, `q31-grant-confirm.png`, `q31-after-grant-badge-in-list.png`.
- Not verified: the last-admin rule is unreachable through the in-app endpoint (self-revoke is refused first), it is proven at service level and via the maintenance panel tests.

### Q32

> (same message)

- Feature: an admin badge (Yönetici) visible next to admins' names (public profile, listing owner, own profile), exposed by the API; SVG/Material icon, not emoji.
- Change: migration `0013_owner_role.sql` rebuilds `v_listings` with `owner_role`; `OwnerOut.is_admin` (listing owner) and `PublicUserOut.is_admin` (public profile); own profile already had `role`. App: `AdminBadge` widget (Material `admin_panel_settings` icon, label "Yönetici") in listing detail owner card, listing card owner row (icon only), public profile, own profile, admin user list.
- Evidence: `tests/api/test_quota_roles.py::test_admin_badge_in_profile_listing_owner_and_me`; widget test for the badge; screenshots `q32-own-profile-badge.png`, `q32-listing-owner-badge.png`, `q32-public-profile-badge.png`, `q32-discover-card-badge.png`, `q32-mobile-profile-badge.png`.
- Not verified: chat/request screens do not show the badge (not in scope: profile, listing owner, own profile).
