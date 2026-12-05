"""tools/updater.py (Q24) testleri: geçici çıplak git deposu + sunucu kopyası, ağ yok.

Yeniden başlatma ve sağlık denetimi taklit edilir: yeniden başlatma komutu bir sayaç dosyasına yazar, sağlık uç noktası
127.0.0.1 üzerindeki küçük bir HTTP sunucusudur. "Bozuk sürüm" senaryosunda sağlık, sunucu kopyasında belirli bir göç
dosyası varken 500 döner; geri dönüşten sonra dosya gidince 200 döner.
"""
from __future__ import annotations

import sqlite3
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from tools import updater

BROKEN_MIGRATION = "db/migrations/0099_broken.sql"


def git(cwd: Path, *args: str) -> str:
    """Test içi git komutu."""
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo: Path, path: str, text: str, message: str) -> str:
    """Geliştirici kopyasında dosya yazar, commit'ler, origin'e iter; yeni commit'i döner."""
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", message)
    git(repo, "push", "-q", "origin", "main")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def world(tmp_path, monkeypatch):
    """Çıplak depo, geliştirici kopyası, sunucu kopyası, canlı DB, sağlık sunucusu ve ayar dosyası."""
    for key, value in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                       "GIT_COMMITTER_EMAIL": "t@t"}.items():
        monkeypatch.setenv(key, value)
    bare, dev, server = tmp_path / "origin.git", tmp_path / "dev", tmp_path / "server"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    subprocess.run(["git", "clone", "-q", str(bare), str(dev)], check=True)
    git(dev, "checkout", "-q", "-b", "main")
    git(dev, "config", "core.autocrlf", "false")
    first = commit(dev, "README.md", "v1\n", "first")
    subprocess.run(["git", "clone", "-q", str(bare), str(server)], check=True)
    git(server, "config", "core.autocrlf", "false")

    live = tmp_path / "live"
    live.mkdir()
    db = live / "destekol.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t (v INTEGER)")
    conn.execute("INSERT INTO t VALUES (1)")
    conn.commit()
    conn.close()

    class Health(BaseHTTPRequestHandler):
        """Sunucu kopyasında bozuk göç dosyası varsa 500, yoksa 200."""

        def do_GET(self):  # noqa: N802
            """Sağlık cevabı."""
            self.send_response(500 if (server / BROKEN_MIGRATION).exists() else 200)
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def log_message(self, *_args):
            """Test çıktısını kirletmesin."""

    http = ThreadingHTTPServer(("127.0.0.1", 0), Health)
    threading.Thread(target=http.serve_forever, daemon=True).start()

    restarts = tmp_path / "restarts.txt"
    # Yeniden başlatma taklidi: sayaç + yeni göç dosyası varsa DB'ye yazar (API açılırken göç uygulanması gibi).
    restart = ('{python} -c "import os,sqlite3; open(\'%s\',\'a\').write(\'r\'); '
               'p=\'%s\'; os.path.exists(p) and sqlite3.connect(\'%s\').execute(\'INSERT INTO t VALUES (2)\')'
               '.connection.commit()"') % (restarts.as_posix(), BROKEN_MIGRATION, db.as_posix())
    values = {
        "REPO_DIR": str(server), "BRANCH": "main", "SERVICE_RESTART_CMD": restart,
        "HEALTH_URL": f"http://127.0.0.1:{http.server_address[1]}/api/v1/health", "HEALTH_RETRIES": "2",
        "HEALTH_DELAY": "0", "RUN_TESTS": "1", "TEST_CMD": '{python} -c "pass"', "WEB_BUILD": "never",
        "FLUTTER_BIN": "flutter-not-installed-xyz", "DATABASE_PATH": str(db), "UPLOAD_DIR": str(live / "uploads"),
        "BACKUP_DIR": str(live / "backups"), "STATE_DIR": str(live / "updates"),
    }
    env_file = tmp_path / "update.env"
    env_file.write_text("".join(f"{k}={v}\n" for k, v in values.items()), encoding="utf-8")

    class World:
        """Testlerin kullandığı tutamaklar."""

    w = World()
    w.dev, w.server, w.db, w.restarts, w.env_file, w.first = dev, server, db, restarts, env_file, first
    w.cfg = lambda **extra: updater.load_config(env_file, extra)
    yield w
    http.shutdown()


def restart_count(w) -> int:
    """Yeniden başlatma taklidinin kaç kez çalıştığı."""
    return len(w.restarts.read_text()) if w.restarts.exists() else 0


def rows(w) -> list[int]:
    """Canlı DB'deki değerler."""
    conn = sqlite3.connect(w.db)
    try:
        return [r[0] for r in conn.execute("SELECT v FROM t ORDER BY v")]
    finally:
        conn.close()


def test_check_reports_up_to_date_then_new_commits(world):
    """Yeni commit yokken güncel; geliştirici iter ise ileride sayısı ve başlıklar gelir, CLI 10 döner."""
    result = updater.check(world.cfg())
    assert result["update_available"] is False and result["ahead"] == 0
    assert updater.main(["--config", str(world.env_file), "check"]) == updater.EXIT_OK
    commit(world.dev, "a.txt", "a", "add feature a")
    commit(world.dev, "b.txt", "b", "fix bug b")
    result = updater.check(world.cfg())
    assert result["update_available"] is True and result["ahead"] == 2
    assert [c.split(" ", 1)[1] for c in result["commits"]] == ["fix bug b", "add feature a"]
    assert updater.main(["--config", str(world.env_file), "check"]) == updater.EXIT_UPDATE_AVAILABLE
    assert git(world.server, "rev-parse", "HEAD") == world.first  # check hiçbir şeyi değiştirmez


def test_apply_without_new_commit_is_noop(world):
    """Yeni commit yoksa yedek, yeniden başlatma yapılmaz; kayıt düşer."""
    record = updater.apply(world.cfg())
    assert record["status"] == "up-to-date"
    assert restart_count(world) == 0 and record["backup"] is None
    assert updater.history(world.cfg())[-1]["status"] == "up-to-date"


def test_apply_success_updates_restarts_and_records(world):
    """Başarılı yol: ileri sarar, yedek alır, bir kez yeniden başlatır, history'ye yazar."""
    new = commit(world.dev, "api.txt", "v2", "new api")
    record = updater.apply(world.cfg(), trigger="timer")
    assert record["status"] == "updated", record
    assert git(world.server, "rev-parse", "HEAD") == new
    assert restart_count(world) == 1
    assert (Path(record["backup"]) / "destekol.db").exists()
    assert [s["name"] for s in record["steps"]] == ["fetch", "backup", "pull", "tests", "web", "restart", "health"]
    last = updater.history(world.cfg())[-1]
    assert last["status"] == "updated" and last["trigger"] == "timer" and last["to"] == new
    assert updater.main(["--config", str(world.env_file), "history"]) == updater.EXIT_OK
    assert updater.status(world.cfg())["running"] is False


def test_failing_tests_roll_back_without_restart(world):
    """Testler bozuksa eski commit'e dönülür; API hiç yeniden başlatılmadığı için DB'ye dokunulmaz."""
    commit(world.dev, "api.txt", "v2", "broken tests")
    cfg = world.cfg(TEST_CMD='{python} -c "import sys; sys.exit(3)"')
    record = updater.apply(cfg)
    assert record["status"] == "rolled-back", record
    assert git(world.server, "rev-parse", "HEAD") == world.first
    assert restart_count(world) == 0 and record["db_restored"] is False
    assert updater._exit_code(record) == updater.EXIT_FAILED


def test_failing_health_after_migration_restores_database(world):
    """Yeni göçle açılan sürüm sağlıksızsa: git geri, DB yedekten geri, tekrar başlat, sağlık geçer."""
    commit(world.dev, BROKEN_MIGRATION, "SELECT 1;", "broken migration")
    record = updater.apply(world.cfg(RUN_TESTS="0"))
    assert record["status"] == "rolled-back", record
    assert record["migrations_changed"] is True and record["db_restored"] is True
    assert git(world.server, "rev-parse", "HEAD") == world.first
    assert rows(world) == [1]  # göçün yazdığı satır yedekle geri alındı
    assert restart_count(world) == 2
    assert [s["name"] for s in record["steps"] if s["name"].startswith("rollback")] == [
        "rollback-git", "rollback-db", "rollback-restart", "rollback-health"]


def test_failing_health_without_migration_keeps_database(world):
    """Göç gelmediyse DB geri yüklenmez (aradaki kullanıcı verisi kaybolmasın)."""
    commit(world.dev, "api.txt", "v2", "no migration")
    with sqlite3.connect(world.db) as conn:
        conn.execute("INSERT INTO t VALUES (5)")
    cfg = world.cfg(HEALTH_URL="http://127.0.0.1:9/none", HEALTH_RETRIES="1")
    record = updater.apply(cfg)
    # Sağlık adresi hiç cevap vermediği için geri dönüş sonrası denetim de geçmez.
    assert record["status"] == "rollback-failed"
    assert record["db_restored"] is False and rows(world) == [1, 5]
    assert git(world.server, "rev-parse", "HEAD") == world.first
    assert updater._exit_code(record) == updater.EXIT_ROLLBACK_FAILED


def test_lock_prevents_concurrent_apply(world):
    """Kilit tutulurken ikinci güncelleme hiçbir şey yapmadan 'busy' döner."""
    commit(world.dev, "api.txt", "v2", "new")
    cfg = world.cfg()
    with updater.Lock(cfg.lock_file):
        record = updater.apply(cfg)
        assert updater.status(cfg)["running"] is True
    assert record["status"] == "busy"
    assert git(world.server, "rev-parse", "HEAD") == world.first and restart_count(world) == 0
    assert updater.apply(cfg)["status"] == "updated"  # kilit kalkınca çalışır
    assert [r["status"] for r in updater.history(cfg)] == ["busy", "updated"]


def test_dirty_checkout_is_refused(world):
    """Sunucuda elle değiştirilmiş izlenen dosya varsa güncelleme yapılmaz (reset --hard onu silerdi)."""
    commit(world.dev, "api.txt", "v2", "new")
    (world.server / "README.md").write_text("local edit", encoding="utf-8")
    record = updater.apply(world.cfg())
    assert record["status"] == "failed" and "commit edilmemiş" in record["error"]
    assert git(world.server, "rev-parse", "HEAD") == world.first


def test_web_auto_without_flutter_keeps_old_web_and_warns(world):
    """WEB_BUILD=auto, app/ değişti, flutter yok: güncelleme sürer, eski web yerinde kalır, uyarı yazılır."""
    web = world.server / "app" / "build" / "web"
    web.mkdir(parents=True)
    (web / "index.html").write_text("old", encoding="utf-8")
    commit(world.dev, "app/lib/main.dart", "void main() {}", "app change")
    record = updater.apply(world.cfg(WEB_BUILD="auto"))
    assert record["status"] == "updated", record
    assert record["warnings"] == [updater.MESSAGES["no_flutter"]]
    assert (web / "index.html").read_text(encoding="utf-8") == "old"


def test_web_always_without_flutter_rolls_back(world):
    """WEB_BUILD=always iken flutter yoksa güncelleme geri alınır."""
    commit(world.dev, "app/lib/main.dart", "void main() {}", "app change")
    record = updater.apply(world.cfg(WEB_BUILD="always"))
    assert record["status"] == "rolled-back"
    assert git(world.server, "rev-parse", "HEAD") == world.first
