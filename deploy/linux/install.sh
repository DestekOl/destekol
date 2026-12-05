#!/usr/bin/env bash
# Otomatik guncellemeyi kurar veya ayarlarini yeniler. Tekrar tekrar calistirilabilir (idempotent).
# Kullanim: sudo deploy/linux/install.sh
# Yaptiklari: deploy/update.env'i okur, systemd birimlerini /etc/systemd/system altina yazar (zamanlayicinin
# OnCalendar degeri SCHEDULE'dan gelir), yalniz API'yi yeniden baslatma komutu icin sifresiz sudo izni verir,
# zamanlayiciyi etkinlestirir.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
ENV_FILE="$APP_DIR/deploy/update.env"
UNIT_DIR=/etc/systemd/system
SUDOERS_FILE=/etc/sudoers.d/destekol-update

if [[ $EUID -ne 0 ]]; then
    echo "root olarak calistirin: sudo $0" >&2
    exit 1
fi
if [[ ! -f "$ENV_FILE" ]]; then
    cp "$APP_DIR/deploy/update.env.example" "$ENV_FILE"
    chown --reference="$APP_DIR" "$ENV_FILE"
    echo "$ENV_FILE olusturuldu. SERVICE_NAME, API_PORT/HEALTH_URL, DATABASE_PATH ve SCHEDULE'i kontrol edip yeniden calistirin."
    exit 1
fi

# update.env'den tek deger okur (dosya kaynak olarak calistirilmaz: degerlerde bosluk ve {python} gibi yer tutucular var).
get() {
    local value
    value="$(grep -E "^[[:space:]]*$1=" "$ENV_FILE" | tail -n 1 | cut -d= -f2- || true)"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%"${value##*[![:space:]]}"}"
    value="${value%\"}"; value="${value#\"}"; value="${value%\'}"; value="${value#\'}"
    printf '%s' "${value:-$2}"
}
# Goreli yolu APP_DIR'e gore mutlaklastirir.
abs() { [[ "$1" = /* ]] && printf '%s' "$1" || printf '%s' "$APP_DIR/$1"; }

SCHEDULE="$(get SCHEDULE '*-*-* 04:00:00')"
SERVICE_NAME="$(get SERVICE_NAME destekol-api)"
API_PORT="$(get API_PORT 8090)"
RUN_AS="$(get RUN_AS "$(stat -c %U "$APP_DIR")")"
INSTALL_API_UNIT="$(get INSTALL_API_UNIT 0)"
INSTALL_MAINTENANCE="$(get INSTALL_MAINTENANCE 1)"
MAINTENANCE_PORT="$(get MAINTENANCE_PORT 8091)"
MAINTENANCE_HOST="$(get MAINTENANCE_HOST 127.0.0.1)"
DATABASE_PATH="$(abs "$(get DATABASE_PATH data/live/destekol.db)")"
UPLOAD_DIR="$(abs "$(get UPLOAD_DIR data/live/uploads)")"
STATE_DIR="$(abs "$(get STATE_DIR data/live/updates)")"

# Degerler sudoers ve birim dosyalarina yazilacagi icin siki denetlenir.
[[ "$SERVICE_NAME" =~ ^[A-Za-z0-9@._-]+$ ]] || { echo "Gecersiz SERVICE_NAME: $SERVICE_NAME" >&2; exit 1; }
[[ "$API_PORT" =~ ^[0-9]+$ ]] || { echo "Gecersiz API_PORT: $API_PORT" >&2; exit 1; }
[[ "$MAINTENANCE_PORT" =~ ^[0-9]+$ ]] || { echo "Gecersiz MAINTENANCE_PORT: $MAINTENANCE_PORT" >&2; exit 1; }
# Bakim paneli yalniz loopback'te dinleyebilir (uygulama da ayni kurali denetler).
[[ "$MAINTENANCE_HOST" =~ ^(127\.[0-9]+\.[0-9]+\.[0-9]+|::1|localhost)$ ]] || { echo "MAINTENANCE_HOST loopback olmali: $MAINTENANCE_HOST" >&2; exit 1; }
id -u "$RUN_AS" >/dev/null 2>&1 || { echo "Kullanici yok: $RUN_AS" >&2; exit 1; }
systemd-analyze calendar "$SCHEDULE" >/dev/null || { echo "Gecersiz SCHEDULE: $SCHEDULE" >&2; exit 1; }
[[ -x "$APP_DIR/.venv/bin/python" ]] || { echo "$APP_DIR/.venv/bin/python yok" >&2; exit 1; }

# Sablondaki @ALAN@ yer tutucularini doldurur. Bash degisimi kullanilir (sed'in & ve ayirac kacirma derdi yok);
# degistirilen deger tirnak icinde oldugu icin & ozel anlam tasimaz.
render() {
    local text
    text="$(cat "$1")"
    text="${text//@APP_DIR@/"$APP_DIR"}"
    text="${text//@RUN_AS@/"$RUN_AS"}"
    text="${text//@SCHEDULE@/"$SCHEDULE"}"
    text="${text//@API_PORT@/"$API_PORT"}"
    text="${text//@MAINTENANCE_PORT@/"$MAINTENANCE_PORT"}"
    text="${text//@DATABASE_PATH@/"$DATABASE_PATH"}"
    text="${text//@UPLOAD_DIR@/"$UPLOAD_DIR"}"
    printf '%s\n' "$text" > "$2"
    chmod 0644 "$2"
}

render "$SCRIPT_DIR/destekol-update.service" "$UNIT_DIR/destekol-update.service"
render "$SCRIPT_DIR/destekol-update.timer" "$UNIT_DIR/destekol-update.timer"
if [[ "$INSTALL_API_UNIT" == "1" ]]; then
    render "$SCRIPT_DIR/destekol-api.service" "$UNIT_DIR/$SERVICE_NAME.service"
    echo "API servisi yazildi: $UNIT_DIR/$SERVICE_NAME.service (baslatmak: sudo systemctl enable --now $SERVICE_NAME)"
fi

# Bakim paneli (varsayilan acik): 127.0.0.1'de dinleyen ayri servis. Parola ayarlanana kadar yalniz yonerge gosterir.
if [[ "$INSTALL_MAINTENANCE" == "1" ]]; then
    render "$SCRIPT_DIR/destekol-maintenance.service" "$UNIT_DIR/destekol-maintenance.service"
    echo "Bakim paneli yazildi. Parola: cd $APP_DIR && .venv/bin/python -m maintenance set-password"
fi

# Guncelleyici root degilse API'yi yeniden baslatabilmesi icin yalniz bu iki komuta sifresiz sudo.
if [[ "$RUN_AS" != "root" ]]; then
    SYSTEMCTL="$(command -v systemctl)"
    tmp="$(mktemp)"
    printf '%s ALL=(root) NOPASSWD: %s restart %s, %s restart %s.service\n' \
        "$RUN_AS" "$SYSTEMCTL" "$SERVICE_NAME" "$SYSTEMCTL" "$SERVICE_NAME" > "$tmp"
    visudo -cf "$tmp" >/dev/null
    install -m 0440 -o root -g root "$tmp" "$SUDOERS_FILE"
    rm -f "$tmp"
fi

install -d -o "$RUN_AS" "$STATE_DIR"
systemctl daemon-reload
systemctl enable destekol-update.timer >/dev/null
systemctl restart destekol-update.timer
if [[ "$INSTALL_MAINTENANCE" == "1" ]]; then
    systemctl enable destekol-maintenance.service >/dev/null
    systemctl restart destekol-maintenance.service
    echo "Bakim paneli: ssh -L $MAINTENANCE_PORT:127.0.0.1:$MAINTENANCE_PORT $RUN_AS@<sunucu>  ->  http://127.0.0.1:$MAINTENANCE_PORT"
fi
echo "Kuruldu. Zamanlama: $SCHEDULE  (kullanici: $RUN_AS, servis: $SERVICE_NAME)"
systemctl list-timers destekol-update.timer --no-pager
