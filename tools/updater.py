"""Sunucunun kendini GitHub deposundan güvenli biçimde güncellemesi (Q24).

Akış (apply): kilit al -> yeni commit var mı bak -> veritabanını yedekle -> git merge --ff-only -> gerekirse pip ->
testler -> web derlemesi (WEB_BUILD) -> API'yi yeniden başlat -> sağlık denetimi. Herhangi bir adım bozulursa eski
commit'e dönülür (git reset --hard), yeni göç (migration) dosyası gelmiş ve API yeni kodla açılmışsa veritabanı da
yedekten geri yüklenir, API yeniden başlatılıp tekrar denetlenir. Her çalışma history.jsonl dosyasına bir satır yazar.

Ayarlar deploy/update.env dosyasından okunur (şablon: deploy/update.env.example). Kurulum: deploy/linux/README.md.
Kullanım: python -m tools.updater check | apply | history [-n 10] | status   [--config yol]
Python'dan: check(), apply(), history(), status() (Q25 bakım paneli bunları çağırır).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "deploy" / "update.env"
BACKUP_SCRIPT = Path(__file__).resolve().with_name("backup.py")

# Çıkış kodları: systemd ve panel sonucu bunlardan okur.
EXIT_OK, EXIT_FAILED, EXIT_BUSY, EXIT_ROLLBACK_FAILED, EXIT_UPDATE_AVAILABLE = 0, 1, 2, 3, 10

# Kullanıcıya görünen bütün metinler tek yerde.
MESSAGES = {
    "up_to_date": "Güncel: {commit} ({branch}).",
    "update_available": "Yeni sürüm var: {count} commit ({current} -> {remote}).",
    "busy": "Başka bir güncelleme sürüyor (kilit: {lock}).",
    "dirty": "Sunucudaki çalışma kopyasında commit edilmemiş değişiklik var; güncelleme yapılmadı. `git status` ile bakın.",
    "diverged": "Sunucudaki commit {current}, {remote} dalının gerisinde değil (ayrışmış); ileri sarılamaz.",
    "no_database": "Veritabanı bulunamadı: {path}. update.env içindeki DATABASE_PATH değerini düzeltin.",
    "no_flutter": "Flutter sunucuda yok: web arayüzü yeniden derlenmedi, eski web dosyaları yerinde duruyor. "
                  "Yeni arayüzü kendi bilgisayarınızda derleyip kopyalayın (deploy/linux/README.md).",
    "flutter_required": "WEB_BUILD=always ama `{flutter}` bulunamadı.",
    "health_failed": "Sağlık denetimi geçmedi: {url} ({error}).",
    "command_failed": "Komut başarısız ({code}): {cmd}\n{output}",
    "updated": "Güncellendi: {old} -> {new}.",
    "rolled_back": "Güncelleme başarısız, {old} sürümüne geri dönüldü: {error}",
    "rollback_failed": "Güncelleme başarısız VE geri dönüş de bozuldu, elle bakın: {error}",
    "db_restored": "Yeni göç dosyası gelmişti, veritabanı yedekten geri yüklendi: {path}",
    "no_history": "Henüz kayıtlı güncelleme yok.",
    "config_missing": "Ayar dosyası yok ({path}); varsayılanlar kullanılıyor.",
    "step": "[{step}] {detail}",
}

# Ayar anahtarları ve varsayılanları. Göreli yollar REPO_DIR'e göre çözülür.
DEFAULTS = {
    "REPO_DIR": str(ROOT),
    "REMOTE": "origin",
    "BRANCH": "main",
    "SCHEDULE": "*-*-* 04:00:00",
    "SERVICE_NAME": "destekol-api",
    "SERVICE_RESTART_CMD": "sudo -n systemctl restart {service}",
    "API_PORT": "8090",
    "HEALTH_URL": "http://127.0.0.1:8090/api/v1/health",
    "HEALTH_RETRIES": "10",
    "HEALTH_DELAY": "3",
    "RUN_TESTS": "1",
    "TEST_CMD": "{python} -m pytest -q",
    "REQUIREMENTS": "requirements-dev.txt",
    "WEB_BUILD": "auto",
    "FLUTTER_BIN": "flutter",
    "WEB_BUILD_CMD": "{flutter} build web --release",
    "WEB_DIR": "app/build/web",
    "DATABASE_PATH": "data/live/destekol.db",
    "UPLOAD_DIR": "data/live/uploads",
    "BACKUP_DIR": "data/live/backups",
    "STATE_DIR": "data/live/updates",
    "COMMAND_TIMEOUT": "1800",
}


@dataclass
class Config:
    """update.env değerlerinin türlenmiş hali."""

    repo_dir: Path
    remote: str
    branch: str
    schedule: str
    service: str
    restart_cmd: str
    health_url: str
    health_retries: int
    health_delay: float
    run_tests: bool
    test_cmd: str
    requirements: str
    web_build: str
    flutter: str
    web_build_cmd: str
    web_dir: Path
    database_path: Path
    upload_dir: Path
    backup_dir: Path
    state_dir: Path
    timeout: int
    python: str = field(default=sys.executable)

    @property
    def history_file(self) -> Path:
        """Her çalışmanın JSON satırı."""
        return self.state_dir / "history.jsonl"

    @property
    def log_file(self) -> Path:
        """İnsan okuyacak düz günlük."""
        return self.state_dir / "update.log"

    @property
    def lock_file(self) -> Path:
        """Aynı anda iki güncellemeyi engelleyen kilit."""
        return self.state_dir / "update.lock"


def read_env_file(path: Path) -> dict[str, str]:
    """KEY=VALUE satırlarını okur; boş satır ve # açıklamaları atlanır, çevreleyen tırnaklar soyulur."""
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key.strip()] = value
    return values


def load_config(path: Path | str | None = None, values: dict[str, str] | None = None) -> Config:
    """Varsayılanlar < ayar dosyası < values (testler ve panel için) sırasıyla birleştirir."""
    path = Path(path or os.environ.get("DESTEKOL_UPDATE_ENV") or DEFAULT_CONFIG)
    merged = dict(DEFAULTS)
    if path.exists():
        merged.update(read_env_file(path))
    merged.update(values or {})
    repo = Path(merged["REPO_DIR"]).resolve()

    def resolve(key: str) -> Path:
        """Göreli yolu depo köküne göre mutlaklaştırır."""
        p = Path(merged[key])
        return p if p.is_absolute() else repo / p

    return Config(
        repo_dir=repo, remote=merged["REMOTE"], branch=merged["BRANCH"], schedule=merged["SCHEDULE"],
        service=merged["SERVICE_NAME"], restart_cmd=merged["SERVICE_RESTART_CMD"], health_url=merged["HEALTH_URL"],
        health_retries=int(merged["HEALTH_RETRIES"]), health_delay=float(merged["HEALTH_DELAY"]),
        run_tests=merged["RUN_TESTS"].lower() in ("1", "true", "yes", "on"), test_cmd=merged["TEST_CMD"],
        requirements=merged["REQUIREMENTS"], web_build=merged["WEB_BUILD"].lower(), flutter=merged["FLUTTER_BIN"],
        web_build_cmd=merged["WEB_BUILD_CMD"], web_dir=resolve("WEB_DIR"), database_path=resolve("DATABASE_PATH"),
        upload_dir=resolve("UPLOAD_DIR"), backup_dir=resolve("BACKUP_DIR"), state_dir=resolve("STATE_DIR"),
        timeout=int(merged["COMMAND_TIMEOUT"]),
    )


class StepFailed(RuntimeError):
    """Bir güncelleme adımı bozuldu; mesaj kullanıcıya gösterilir."""


class Busy(RuntimeError):
    """Kilit başka bir süreçte."""


class Lock:
    """İşletim sistemi dosya kilidi: süreç ölürse kilit kendiliğinden kalkar (bayat kilit kalmaz)."""

    def __init__(self, path: Path) -> None:
        """Kilit dosyasının yolunu saklar."""
        self.path, self._fh = path, None

    def acquire(self) -> None:
        """Beklemeden kilitler; tutuluyorsa Busy fırlatır."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+")
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            fh.close()
            raise Busy(MESSAGES["busy"].format(lock=self.path)) from exc
        self._fh = fh

    def release(self) -> None:
        """Kilidi bırakır."""
        if self._fh is None:
            return
        if os.name == "nt":
            import msvcrt
            self._fh.seek(0)
            msvcrt.locking(self._fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(self._fh, fcntl.LOCK_UN)
        self._fh.close()
        self._fh = None

    def __enter__(self) -> "Lock":
        """with bloğu için."""
        self.acquire()
        return self

    def __exit__(self, *_exc) -> None:
        """with bloğu için."""
        self.release()


def _now() -> str:
    """UTC zaman damgası."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log(cfg: Config, text: str) -> None:
    """Hem ekrana (systemd günlüğü) hem update.log dosyasına yazar."""
    print(text, flush=True)
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    with open(cfg.log_file, "a", encoding="utf-8") as fh:
        fh.write(f"{_now()} {text}\n")


def _expand(cfg: Config, cmd: str) -> str:
    """Komuttaki {python}, {service} ve {flutter} yer tutucularını doldurur."""
    return cmd.format(python=f'"{cfg.python}"', service=cfg.service, flutter=cfg.flutter)


def _run(cfg: Config, cmd: str, cwd: Path | None = None) -> str:
    """Kabuk komutu çalıştırır; sıfırdan farklı çıkışta StepFailed (çıktının sonuyla) fırlatır."""
    try:
        proc = subprocess.run(cmd, shell=True, cwd=cwd or cfg.repo_dir, capture_output=True, text=True,
                              timeout=cfg.timeout, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        raise StepFailed(MESSAGES["command_failed"].format(code="timeout", cmd=cmd, output="")) from exc
    output = (proc.stdout + proc.stderr).strip()
    if proc.returncode != 0:
        raise StepFailed(MESSAGES["command_failed"].format(code=proc.returncode, cmd=cmd, output=output[-2000:]))
    return output


def _git(cfg: Config, *args: str) -> str:
    """git komutu; hata StepFailed olur."""
    proc = subprocess.run(["git", "-C", str(cfg.repo_dir), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=cfg.timeout)
    if proc.returncode != 0:
        raise StepFailed(MESSAGES["command_failed"].format(code=proc.returncode, cmd="git " + " ".join(args),
                                                           output=(proc.stdout + proc.stderr).strip()[-2000:]))
    return proc.stdout.strip()


def _health(cfg: Config) -> None:
    """HEALTH_URL 200 dönene kadar HEALTH_RETRIES kez dener."""
    error = ""
    for attempt in range(max(cfg.health_retries, 1)):
        if attempt:
            time.sleep(cfg.health_delay)
        try:
            with urllib.request.urlopen(cfg.health_url, timeout=5) as response:
                if response.status == 200:
                    return
                error = f"HTTP {response.status}"
        except Exception as exc:  # bağlantı reddi, zaman aşımı, 5xx: hepsi "henüz ayakta değil"
            error = str(exc)
    raise StepFailed(MESSAGES["health_failed"].format(url=cfg.health_url, error=error))


def check(cfg: Config | None = None) -> dict:
    """git fetch yapar; uzak dalın ileride olup olmadığını ve yeni commit başlıklarını döner."""
    cfg = cfg or load_config()
    _git(cfg, "fetch", "--quiet", cfg.remote, cfg.branch)
    current = _git(cfg, "rev-parse", "HEAD")
    remote = _git(cfg, "rev-parse", f"{cfg.remote}/{cfg.branch}")
    span = f"HEAD..{cfg.remote}/{cfg.branch}"
    log = _git(cfg, "log", "--format=%h %s", span)
    commits = log.splitlines() if log else []
    result = {"branch": cfg.branch, "current": current, "remote": remote, "ahead": len(commits),
              "commits": commits, "update_available": bool(commits)}
    if commits:
        result["message"] = MESSAGES["update_available"].format(count=len(commits), current=current[:7],
                                                                remote=remote[:7])
    else:
        result["message"] = MESSAGES["up_to_date"].format(commit=current[:7], branch=cfg.branch)
    return result


def _backup_database(cfg: Config) -> Path:
    """tools/backup.py ile tutarlı DB + fotoğraf yedeği alır, yedek klasörünü döner."""
    if not cfg.database_path.exists():
        raise StepFailed(MESSAGES["no_database"].format(path=cfg.database_path))
    env = dict(os.environ, DATABASE_PATH=str(cfg.database_path), UPLOAD_DIR=str(cfg.upload_dir))
    proc = subprocess.run([cfg.python, str(BACKUP_SCRIPT), str(cfg.backup_dir)], capture_output=True, text=True,
                          env=env, timeout=cfg.timeout)
    if proc.returncode != 0:
        raise StepFailed(MESSAGES["command_failed"].format(code=proc.returncode, cmd="backup",
                                                           output=(proc.stdout + proc.stderr)[-2000:]))
    return Path(proc.stdout.strip().splitlines()[-1])


def _restore_database(cfg: Config, backup: Path) -> None:
    """Yedeği SQLite backup arayüzüyle canlı dosyanın üstüne yazar (açık bağlantı olsa bile tutarlı)."""
    source = sqlite3.connect(backup / "destekol.db")
    target = sqlite3.connect(cfg.database_path)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()


def _build_web(cfg: Config, changed: list[str], record: dict) -> Path | None:
    """WEB_BUILD kuralına göre web arayüzünü derler; geri dönüş için eski web klasörünün kopyasını döner."""
    if cfg.web_build == "never":
        return None
    if cfg.web_build == "auto" and not any(p.startswith("app/") for p in changed):
        return None
    if shutil.which(cfg.flutter) is None:
        if cfg.web_build == "always":
            raise StepFailed(MESSAGES["flutter_required"].format(flutter=cfg.flutter))
        record["warnings"].append(MESSAGES["no_flutter"])
        _log(cfg, MESSAGES["no_flutter"])
        return None
    previous = cfg.state_dir / "web.prev"
    shutil.rmtree(previous, ignore_errors=True)
    if cfg.web_dir.exists():
        shutil.copytree(cfg.web_dir, previous)
    _run(cfg, _expand(cfg, cfg.web_build_cmd), cwd=cfg.repo_dir / "app")
    built = cfg.repo_dir / "app" / "build" / "web"
    if built.resolve() != cfg.web_dir.resolve():
        shutil.rmtree(cfg.web_dir, ignore_errors=True)
        shutil.copytree(built, cfg.web_dir)
    return previous


def _append_history(cfg: Config, record: dict) -> None:
    """Çalışma kaydını history.jsonl dosyasına ekler."""
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    with open(cfg.history_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def apply(cfg: Config | None = None, trigger: str = "manual") -> dict:
    """Güvenli güncelleme hattını çalıştırır ve çalışma kaydını döner (history'ye de yazılır)."""
    cfg = cfg or load_config()
    record = {"started": _now(), "trigger": trigger, "branch": cfg.branch, "status": "", "from": None, "to": None,
              "commits": [], "steps": [], "warnings": [], "backup": None, "migrations_changed": False,
              "db_restored": False, "error": None}
    lock = Lock(cfg.lock_file)
    try:
        lock.acquire()
    except Busy as exc:
        record.update(status="busy", error=str(exc), finished=_now())
        _log(cfg, str(exc))
        _append_history(cfg, record)
        return record
    try:
        _apply_locked(cfg, record)
    except StepFailed as exc:  # henüz hiçbir şey değişmeden önceki hatalar (fetch, kirli kopya, yedek)
        record.update(status="failed", error=str(exc))
        _log(cfg, str(exc))
    finally:
        lock.release()
    record["finished"] = _now()
    _append_history(cfg, record)
    return record


def _apply_locked(cfg: Config, record: dict) -> None:
    """apply() gövdesi; kilit tutulurken çalışır."""

    def step(name: str, func, *args):
        """Adımı çalıştırır, kayda ve günlüğe yazar; hata StepFailed olarak yükselir."""
        _log(cfg, MESSAGES["step"].format(step=name, detail="..."))
        try:
            result = func(*args)
        except StepFailed as exc:
            record["steps"].append({"name": name, "ok": False, "detail": str(exc)[-500:]})
            raise
        except Exception as exc:
            record["steps"].append({"name": name, "ok": False, "detail": repr(exc)})
            raise StepFailed(f"{name}: {exc!r}") from exc
        record["steps"].append({"name": name, "ok": True})
        return result

    if _git(cfg, "status", "--porcelain", "--untracked-files=no"):
        raise StepFailed(MESSAGES["dirty"])
    info = step("fetch", check, cfg)
    old, new = info["current"], info["remote"]
    record.update({"from": old, "to": new, "commits": info["commits"]})
    if not info["update_available"]:
        record["status"] = "up-to-date"
        _log(cfg, info["message"])
        return
    try:
        _git(cfg, "merge-base", "--is-ancestor", old, new)
    except StepFailed:
        raise StepFailed(MESSAGES["diverged"].format(current=old[:7], remote=f"{cfg.remote}/{cfg.branch}"))
    _log(cfg, info["message"])
    record["backup"] = str(step("backup", _backup_database, cfg))

    changed = _git(cfg, "diff", "--name-only", old, new).splitlines()
    record["migrations_changed"] = any(p.startswith("db/migrations/") for p in changed)
    requirements_changed = any(Path(p).name.startswith("requirements") for p in changed)
    pip_cmd = f'"{cfg.python}" -m pip install -q -r {cfg.requirements}'
    state = {"restarted": False, "web_prev": None}
    try:
        step("pull", _git, cfg, "merge", "--ff-only", f"{cfg.remote}/{cfg.branch}")
        if requirements_changed:
            step("pip", _run, cfg, pip_cmd)
        if cfg.run_tests:
            step("tests", _run, cfg, _expand(cfg, cfg.test_cmd))
        state["web_prev"] = step("web", _build_web, cfg, changed, record)
        state["restarted"] = True
        step("restart", _run, cfg, _expand(cfg, cfg.restart_cmd))
        step("health", _health, cfg)
    except StepFailed as exc:
        record["error"] = str(exc)
        _rollback(cfg, record, old, requirements_changed, pip_cmd, state, step)
        return
    record["status"] = "updated"
    _log(cfg, MESSAGES["updated"].format(old=old[:7], new=new[:7]))


def _rollback(cfg: Config, record: dict, old: str, requirements_changed: bool, pip_cmd: str, state: dict,
              step) -> None:
    """Eski commit'e döner. DB yalnız yeni göç geldiyse ve API yeni kodla açıldıysa (göç uygulandıysa) geri yüklenir."""
    error = record["error"]
    try:
        step("rollback-git", _git, cfg, "reset", "--hard", old)
        if requirements_changed:
            step("rollback-pip", _run, cfg, pip_cmd)
        if state["web_prev"] is not None and Path(state["web_prev"]).exists():
            shutil.rmtree(cfg.web_dir, ignore_errors=True)
            step("rollback-web", shutil.copytree, state["web_prev"], cfg.web_dir)
        if state["restarted"]:
            if record["migrations_changed"]:
                step("rollback-db", _restore_database, cfg, Path(record["backup"]))
                record["db_restored"] = True
                _log(cfg, MESSAGES["db_restored"].format(path=record["backup"]))
            step("rollback-restart", _run, cfg, _expand(cfg, cfg.restart_cmd))
            step("rollback-health", _health, cfg)
    except StepFailed as exc:
        record.update(status="rollback-failed", error=f"{error}\n---\n{exc}")
        _log(cfg, MESSAGES["rollback_failed"].format(error=record["error"]))
        return
    record["status"] = "rolled-back"
    _log(cfg, MESSAGES["rolled_back"].format(old=old[:7], error=error))


def history(cfg: Config | None = None, limit: int = 20) -> list[dict]:
    """Son `limit` çalışma kaydı, en yenisi sonda."""
    cfg = cfg or load_config()
    if not cfg.history_file.exists():
        return []
    lines = cfg.history_file.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines[-limit:] if line.strip()]


def status(cfg: Config | None = None) -> dict:
    """Ağ kullanmadan anlık durum: mevcut commit, dal, takvim, kilit, son çalışma."""
    cfg = cfg or load_config()
    running = False
    if cfg.lock_file.exists():  # salt okuma: kilit dosyası yoksa klasör de oluşturulmaz
        lock = Lock(cfg.lock_file)
        try:
            lock.acquire()
            lock.release()
        except Busy:
            running = True
    last = history(cfg, 1)
    return {"commit": _git(cfg, "log", "-1", "--format=%h %s (%ci)"), "branch": cfg.branch,
            "schedule": cfg.schedule, "service": cfg.service, "running": running,
            "last_run": last[0] if last else None}


def _exit_code(record: dict) -> int:
    """apply kaydını çıkış koduna çevirir."""
    return {"updated": EXIT_OK, "up-to-date": EXIT_OK, "busy": EXIT_BUSY,
            "rollback-failed": EXIT_ROLLBACK_FAILED}.get(record["status"], EXIT_FAILED)


def main(argv: list[str] | None = None) -> int:
    """Komut satırı girişi."""
    parser = argparse.ArgumentParser(prog="python -m tools.updater", description=__doc__.splitlines()[0])
    parser.add_argument("--config", help="update.env yolu (varsayılan deploy/update.env)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="güncelleme denetle (0: güncel, 10: yeni sürüm var)")
    apply_parser = sub.add_parser("apply", help="şimdi güncelle")
    apply_parser.add_argument("--trigger", default="manual", help="kayda yazılır: manual, timer, panel")
    hist = sub.add_parser("history", help="son güncellemeler")
    hist.add_argument("-n", type=int, default=10)
    sub.add_parser("status", help="anlık durum")
    args = parser.parse_args(argv)

    config_path = Path(args.config or os.environ.get("DESTEKOL_UPDATE_ENV") or DEFAULT_CONFIG)
    if not config_path.exists():
        print(MESSAGES["config_missing"].format(path=config_path), file=sys.stderr)
    cfg = load_config(config_path)
    if args.command == "check":
        try:
            result = check(cfg)
        except StepFailed as exc:
            print(exc, file=sys.stderr)
            return EXIT_FAILED
        print(result["message"])
        for line in result["commits"]:
            print("  " + line)
        return EXIT_UPDATE_AVAILABLE if result["update_available"] else EXIT_OK
    if args.command == "apply":
        record = apply(cfg, trigger=args.trigger)
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return _exit_code(record)
    if args.command == "history":
        records = history(cfg, args.n)
        if not records:
            print(MESSAGES["no_history"])
        for r in records:
            span = f"{(r.get('from') or '')[:7]} -> {(r.get('to') or '')[:7]}"
            print(f"{r['started']}  {r['status']:<16} {r['trigger']:<7} {span}  {(r.get('error') or '').splitlines()[0] if r.get('error') else ''}")
        return EXIT_OK
    print(json.dumps(status(cfg), ensure_ascii=False, indent=2))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
