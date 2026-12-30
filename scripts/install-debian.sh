#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT="/opt/nova-tv-os"
LAUNCHER="$PROJECT/launcher/nova-launcher"
SERVICES="$PROJECT/system/services"
SYSTEMD="/etc/systemd/system"

if [[ $EUID -ne 0 ]]; then
    echo "Errore: eseguire come root."
    exit 1
fi

echo "======================================"
echo "       NOVA TV OS INSTALLER"
echo "======================================"

# Verifica repository
for file in \
    system/core/nova_core.py \
    system/sdk/input/remote_input.py \
    system/sdk/media/player.py \
    system/sdk/ui/index.js \
    system/services/nova-core.service \
    system/services/nova-server.service \
    system/services/nova-kiosk.service \
    launcher/nova-launcher/package.json; do

    [[ -f "$PROJECT/$file" ]] || {
        echo "File mancante: $PROJECT/$file"
        exit 1
    }
done

# Verifica ricevitore telecomando IR
REMOTE_DEVICE="/dev/input/by-path/platform-ir-receiver-event"

if [[ ! -e "$REMOTE_DEVICE" ]]; then
    echo "ATTENZIONE: ricevitore IR non trovato: $REMOTE_DEVICE"
    echo "Verificare il collegamento del telecomando prima dell'avvio."
else
    echo "Ricevitore IR trovato: $REMOTE_DEVICE"
fi
export DEBIAN_FRONTEND=noninteractive

echo "[1/6] Installazione dipendenze Debian..."

apt-get update

apt-get install -y \
    git curl wget ca-certificates \
    python3 python3-venv python3-pip python3-flask \
    python3-gi python3-gst-1.0 \
    gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base1.0 \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly \
    gstreamer1.0-libav \
    gstreamer1.0-alsa \
    ffmpeg v4l-utils \
    nodejs npm chromium cage seatd

# Installa il server statico usato dal Launcher Nova
npm install --global serve@14.2.8

echo "[2/6] Preparazione ambiente Python..."

cd "$PROJECT"

python3 -m venv --system-site-packages system/core/venv

if [[ -f requirements.txt ]]; then
    system/core/venv/bin/pip install -r requirements.txt
fi

system/core/venv/bin/python -c \
    "import sys; sys.path.extend(['/usr/lib/python3/dist-packages','/usr/lib/python3.13/dist-packages']); import flask, gi; gi.require_version('Gst','1.0'); from gi.repository import Gst; Gst.init(None); print('Nova Python/GStreamer OK:', Gst.version_string()); print('v4l2slh264dec:', Gst.ElementFactory.find('v4l2slh264dec') is not None); assert Gst.ElementFactory.find('v4l2slh264dec') is not None, 'Decoder hardware H.264 non trovato'; assert Gst.ElementFactory.find('waylandsink') is not None, 'waylandsink non trovato'; print('Decoder hardware H.264: OK'); print('Wayland sink: OK')"

echo "[3/6] Compilazione Launcher..."

cd "$LAUNCHER"

if [[ -f package-lock.json ]]; then
    npm ci
else
    npm install
fi

npm run build

[[ -f dist/index.html ]] || {
    echo "Errore: build Launcher non prodotto."
    exit 1
}

echo "[4/6] Installazione servizi systemd..."

install -m 0644 "$SERVICES/nova-core.service" \
    "$SYSTEMD/nova-core.service"

install -m 0644 "$SERVICES/nova-server.service" \
    "$SYSTEMD/nova-server.service"

install -m 0644 "$SERVICES/nova-kiosk.service" \
    "$SYSTEMD/nova-kiosk.service"

echo "[5/6] Verifica servizi..."

systemd-analyze verify \
    "$SYSTEMD/nova-core.service" \
    "$SYSTEMD/nova-server.service" \
    "$SYSTEMD/nova-kiosk.service"

systemctl daemon-reload

systemctl enable seatd.service
systemctl enable nova-core.service
systemctl enable nova-server.service
systemctl enable nova-kiosk.service

echo "[6/6] Verifica file e componenti..."

cd "$PROJECT"

"$PROJECT/system/core/venv/bin/python" -m py_compile \
    system/core/nova_core.py \
    system/sdk/input/remote_input.py \
    system/sdk/media/player.py

echo
echo "======================================"
echo " NOVA TV OS INSTALLATION COMPLETED"
echo "======================================"
echo "Servizi abilitati:"
systemctl is-enabled seatd.service
systemctl is-enabled nova-core.service
systemctl is-enabled nova-server.service
systemctl is-enabled nova-kiosk.service

echo
echo "Per avviare i servizi: reboot"
echo "======================================"
