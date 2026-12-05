"""Sunucuda üretilen basit HTML sayfaları (şablon motoru yok; her dinamik değer esc() ile kaçışlanır)."""
from __future__ import annotations

from html import escape as esc
from urllib.parse import quote_plus

from maintenance import users as users_service
from maintenance.texts import T

CSS = """
:root{--bg:#f6f7f9;--fg:#1c2330;--muted:#5d6675;--line:#d9dde4;--card:#fff;--accent:#1f5fbf;--danger:#b3261e;--ok:#1a6b3a}
@media(prefers-color-scheme:dark){:root{--bg:#14171c;--fg:#e6e9ee;--muted:#9aa3b2;--line:#2b313b;--card:#1c2027;--accent:#6ea2f0;--danger:#f2837c;--ok:#6cc58d}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif}
header{border-bottom:1px solid var(--line);background:var(--card)}
.bar{max-width:980px;margin:0 auto;padding:10px 16px;display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}
.bar strong{margin-right:auto}nav a{color:var(--muted);text-decoration:none;padding:4px 0}nav a.on{color:var(--fg);border-bottom:2px solid var(--accent)}
main{max-width:980px;margin:0 auto;padding:18px 16px 40px}h1{font-size:20px;margin:0 0 14px}h2{font-size:16px;margin:22px 0 8px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:0 0 14px}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:13px}.table-wrap{overflow-x:auto}
input[type=text],input[type=password],input[type=search]{padding:7px 9px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg);font:inherit;min-width:220px}
button{padding:7px 13px;border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:6px;font:inherit;cursor:pointer}
button.ghost{background:transparent;color:var(--accent)}button.danger{background:var(--danger);border-color:var(--danger)}
form.inline{display:inline}.msg{padding:9px 12px;border-radius:6px;border:1px solid var(--line);background:var(--card);margin:0 0 14px}
.muted{color:var(--muted)}.err{color:var(--danger)}.ok{color:var(--ok)}
pre{background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:10px;overflow-x:auto;white-space:pre-wrap;word-break:break-word;font-size:13px;margin:6px 0}
code{background:var(--bg);padding:1px 5px;border-radius:4px}
"""

NAV = (("users", "/users", "nav_users"), ("update", "/update", "nav_update"),
       ("backups", "/backups", "nav_backups"), ("status", "/status", "nav_status"))


def layout(title: str, body: str, active: str = "", csrf: str = "", flash: list[str] | None = None,
           refresh: int = 0) -> str:
    """Ortak sayfa iskeleti: başlık, gezinme, ileti kutuları. csrf doluysa gezinmede çıkış formu da çıkar."""
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    nav = "".join(f'<a href="{href}"{" class=on" if key == active else ""}>{esc(T[text])}</a>' for key, href, text in NAV) if csrf else ""
    logout = (f'<form class="inline" method="post" action="/logout"><input type="hidden" name="csrf" value="{esc(csrf)}">'
              f'<button class="ghost">{esc(T["logout"])}</button></form>') if csrf else ""
    flashes = "".join(f'<div class="msg">{esc(text)}</div>' for text in (flash or []))
    return (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex">{meta}<title>{esc(title)} - {esc(T["title"])}</title><style>{CSS}</style></head><body>'
            f'<header><div class="bar"><strong>{esc(T["title"])}</strong><nav>{nav}</nav>{logout}</div></header>'
            f'<main><h1>{esc(title)}</h1>{flashes}{body}<p class="muted">{esc(T["local_only"])}</p></main></body></html>')


def post_form(action: str, csrf: str, button: str, hidden: dict[str, str] | None = None, cls: str = "") -> str:
    """Tek düğmeli POST formu (CSRF belirteci her zaman ekli)."""
    fields = "".join(f'<input type="hidden" name="{esc(k)}" value="{esc(v)}">' for k, v in (hidden or {}).items())
    return (f'<form class="inline" method="post" action="{esc(action)}"><input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'{fields}<button class="{cls}">{esc(button)}</button></form>')


def setup_page() -> str:
    """Parola ayarlanmadıysa gösterilen tek sayfa: yönerge."""
    body = (f'<div class="card"><p>{esc(T["setup_body"])}</p><pre>{esc(T["setup_command"])}</pre>'
            f'<p class="muted">{esc(T["setup_after"])}</p></div>')
    return layout(T["setup_title"], body)


def login_page(csrf: str, error: str = "") -> str:
    """Giriş formu."""
    err = f'<p class="err">{esc(error)}</p>' if error else ""
    body = (f'<div class="card">{err}<form method="post" action="/login"><input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<p><label>{esc(T["password"])}<br><input type="password" name="password" autocomplete="current-password" autofocus required></label></p>'
            f'<button>{esc(T["login_button"])}</button></form></div>')
    return layout(T["login_title"], body)


def message_page(title: str, text: str, link: str, csrf: str, active: str = "", ok: bool = False) -> str:
    """Hata/sonuç sayfası ve geri bağlantısı."""
    body = f'<div class="card"><p class="{"ok" if ok else "err"}">{esc(text)}</p><a href="{esc(link)}">{esc(T["back"])}</a></div>'
    return layout(title, body, active, csrf)


def users_page(csrf: str, query: str, rows: list[dict], flash: list[str]) -> str:
    """Kullanıcı arama ve rol tablosu."""
    search = (f'<form method="get" action="/users" class="card"><input type="search" name="q" value="{esc(query)}" '
              f'placeholder="{esc(T["users_search"])}" maxlength="100"> <button>{esc(T["users_search_button"])}</button></form>')
    lines = []
    for u in rows:
        action = "revoke" if u["role"] == "ADMIN" else "grant"
        link = f'/users/{u["id"]}/confirm?action={action}&q={quote_plus(query)}'
        lines.append(f'<tr><td>{esc(users_service.display(u))}</td><td>{esc(u["email"])}</td>'
                     f'<td>{esc(T["role_" + u["role"]])}</td><td>{esc(T["status_" + u["status"]])}</td>'
                     f'<td><a href="{link}">{esc(T[action])}</a></td></tr>')
    table = (f'<div class="card table-wrap"><table><tr><th>{esc(T["col_name"])}</th><th>{esc(T["col_email"])}</th>'
             f'<th>{esc(T["col_role"])}</th><th>{esc(T["col_status"])}</th><th></th></tr>{"".join(lines)}</table></div>'
             if rows else f'<p class="muted">{esc(T["users_empty"])}</p>')
    return layout(T["users_title"], search + table, "users", csrf, flash)


def role_confirm_page(csrf: str, user: dict, action: str, query: str) -> str:
    """Rol değişikliği onay sayfası."""
    text = T["confirm_" + action].format(name=users_service.display(user), email=user["email"])
    form = post_form(f'/users/{user["id"]}/role', csrf, T["confirm"], {"action": action, "confirm": "yes", "q": query},
                     "danger" if action == "revoke" else "")
    body = f'<div class="card"><p>{esc(text)}</p>{form} <a href="/users?q={quote_plus(query)}">{esc(T["cancel"])}</a></div>'
    return layout(T[action], body, "users", csrf)


def _version_span(record: dict) -> str:
    """Kayıttaki eski -> yeni commit kısaltması."""
    return f"{(record.get('from') or '')[:7]} -> {(record.get('to') or '')[:7]}"


def update_page(csrf: str, status: dict, job, history: list[dict], log: list[str], flash: list[str]) -> str:
    """Güncelleme sayfası: durum, denetim sonucu, düğmeler, geçmiş. Sürüyorsa kendini yeniler."""
    running = job.running or bool(status.get("running"))
    parts = [f'<div class="card"><p>{esc(T["update_current"])}: <code>{esc(status.get("commit") or "")}</code><br>'
             f'{esc(T["update_branch"])}: <code>{esc(status["branch"])}</code><br>'
             f'{esc(T["update_schedule"])}: <code>{esc(status["schedule"])}</code></p>']
    if running:
        parts.append(f'<p class="ok">{esc(T["update_running"])}</p>')
    else:
        parts.append(post_form("/update/check", csrf, T["update_check"], cls="ghost") + " "
                     + post_form("/update/apply", csrf, T["update_apply"], {"confirm": "yes"}))
    if status.get("error"):
        parts.append(f'<p class="err">{esc(T["update_check_failed"].format(error=status["error"]))}</p>')
    parts.append(f'<p class="muted">{esc(T["update_panel_note"])}</p></div>')
    if job.last_check_error:
        parts.append(f'<div class="card err">{esc(T["update_check_failed"].format(error=job.last_check_error))}</div>')
    elif job.last_check:
        check = job.last_check
        commits = "".join(f"<li>{esc(line)}</li>" for line in check["commits"])
        listing = f'<p>{esc(T["update_new_commits"])}:</p><ul>{commits}</ul>' if commits else ""
        parts.append(f'<div class="card"><h2>{esc(T["update_last_check"])}</h2><p>{esc(check["message"])}</p>{listing}</div>')
    outcome = job.result or (status.get("last_run") if not running else None)
    if job.error:
        parts.append(f'<div class="card err">{esc(T["update_failed"].format(error=job.error))}</div>')
    elif outcome:
        err = f'<br><span class="err">{esc(outcome["error"])}</span>' if outcome.get("error") else ""
        parts.append(f'<div class="card"><h2>{esc(T["update_result"])}</h2><p>{esc(outcome["status"])} '
                     f'({esc(outcome["trigger"])}) {esc(_version_span(outcome))}{err}</p></div>')
    if running and log:
        parts.append(f'<div class="card"><h2>{esc(T["update_log"])}</h2><pre>{esc(chr(10).join(log))}</pre></div>')
    if history:
        rows = "".join(f'<tr><td>{esc(r["started"])}</td><td>{esc(r["trigger"])}</td><td>{esc(r["status"])}</td>'
                       f'<td>{esc(_version_span(r))}</td><td class="err">{esc((r.get("error") or "")[:200])}</td></tr>'
                       for r in reversed(history))
        parts.append(f'<div class="card table-wrap"><h2>{esc(T["update_history"])}</h2><table><tr><th>{esc(T["col_started"])}</th>'
                     f'<th>{esc(T["col_trigger"])}</th><th>{esc(T["col_result"])}</th><th>{esc(T["col_versions"])}</th>'
                     f'<th>{esc(T["col_error"])}</th></tr>{rows}</table></div>')
    else:
        parts.append(f'<p class="muted">{esc(T["update_no_history"])}</p>')
    return layout(T["update_title"], "".join(parts), "update", csrf, flash, refresh=3 if running else 0)


def _mb(value: int | None) -> str:
    """Bayt -> MB metni."""
    return "-" if value is None else f"{value / (1024 * 1024):.1f} MB"


def backups_page(csrf: str, rows: list[dict], flash: list[str]) -> str:
    """Yedek listesi ve düğmeler."""
    lines = "".join(f'<tr><td><code>{esc(r["name"])}</code></td><td>{_mb(r["db_bytes"])}</td><td>{_mb(r["uploads_bytes"])}</td>'
                    f'<td><a href="/backups/{esc(r["name"])}/restore">{esc(T["restore"])}</a></td></tr>' for r in rows)
    table = (f'<div class="card table-wrap"><table><tr><th>{esc(T["col_backup"])}</th><th>{esc(T["col_db"])}</th>'
             f'<th>{esc(T["col_uploads"])}</th><th></th></tr>{lines}</table></div>' if rows
             else f'<p class="muted">{esc(T["backups_empty"])}</p>')
    return layout(T["backups_title"], f'<div class="card">{post_form("/backups/create", csrf, T["backup_now"])}</div>{table}',
                  "backups", csrf, flash)


def restore_page(csrf: str, name: str) -> str:
    """Geri yükleme onayı: yedeğin adı elle yazılmadan düğme çalışmaz."""
    body = (f'<div class="card"><p class="err">{esc(T["restore_warning"])}</p>'
            f'<form method="post" action="/backups/{esc(name)}/restore"><input type="hidden" name="csrf" value="{esc(csrf)}">'
            f'<p><label>{esc(T["restore_typed"])}: <code>{esc(name)}</code><br><input type="text" name="typed" autocomplete="off" required></label></p>'
            f'<button class="danger">{esc(T["restore_button"])}</button> <a href="/backups">{esc(T["cancel"])}</a></form></div>')
    return layout(T["restore_title"].format(name=name), body, "backups", csrf)


def status_page(csrf: str, report_text: str, error: str, logs: dict[str, list[str]]) -> str:
    """Teşhis raporu ve günlük sonları."""
    parts = [f'<div class="card"><h2>{esc(T["status_report"])}</h2>'
             + (f'<p class="err">{esc(T["status_error"].format(error=error))}</p>' if error else f"<pre>{esc(report_text)}</pre>") + "</div>",
             f'<h2>{esc(T["status_logs"])}</h2>']
    for name, lines in logs.items():
        parts.append(f'<div class="card"><strong>{esc(name)}</strong><pre>{esc(chr(10).join(lines) or T["status_log_empty"])}</pre></div>')
    return layout(T["status_title"], "".join(parts), "status", csrf)
