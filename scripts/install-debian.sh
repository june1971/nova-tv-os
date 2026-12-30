
#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT="/opt/nova-tv-os"
LAUNCHER="$PROJECT/launcher/nova-launcher"
SYSTEMD="/etc/systemd/system"

if [[ $EUID -ne 0 ]]; then
    echo "Esegui come root."
    exit 1
fi

echo "=== NOVA TV OS - DEBIAN INSTALLER ==="

export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y \
    git curl wget ca-certificates \
    python3 python3-venv python3-pip python3-flask \
    python3-gi python3-gst-1.0 \
    gir1.2-gstreamer-1.0 gir1.2-gst-plugins-base1.0 \
    gstreamer1.0-tools gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
    gstreamer1.0-libav ffmpeg v4l-utils \
    nodejs npm chromium cage

echo "[1/5] Dipendenze installate."

cd "$PROJECT"

python3 -m venv --system-site-packages system/core/venv

if [[ -f requirements.txt ]]; then
    system/core/venv/bin/pip install -r requirements.txt
fi

echo "[2/5] Ambiente Python pronto."

cat > "$SYSTEMD/nova-core.service" <<UNIT
[Unit]
Description=Nova TV OS Core
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$PROJECT
ExecStart=$PROJECT/system/core/venv/bin/python $PROJECT/system/core/nova_core.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "[3/5] Servizio Nova Core creato."

cd "$LAUNCHER"

if [[ -f package-lock.json ]]; then
    npm ci
else
    npm install
fi

npm run build

cat > "$SYSTEMD/nova-launcher-web.service" <<UNIT
[Unit]
Description=Nova TV OS Launcher Web Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$LAUNCHER
ExecStart=/usr/bin/python3 -m http.server 8080 --bind 127.0.0.1 --directory $LAUNCHER/dist
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
UNIT

echo "[4/5] Launcher compilato e server configurato."

cat > "$SYSTEMD/nova-kiosk.service" <<'UNIT'
[Unit]
Description=Nova TV OS Graphical Kiosk
Requires=nova-launcher-web.service
After=nova-launcher-web.service nova-core.service
Wants=nova-core.service

[Service]
Type=simple
User=root
RuntimeDirectory=nova-kiosk
RuntimeDirectoryMode=0700
Environment=XDG_RUNTIME_DIR=/run/nova-kiosk
Environment=WAYLAND_DISPLAY=wayland-0
ExecStart=/usr/bin/cage -- /usr/bin/chromium --no-sandbox --kiosk --start-fullscreen --disable-gpu-vulkan --disable-features=OptimizationGuideModelDownloading,OptimizationHintsFetching,OnDeviceModel,VaapiVideoDecoder http://127.0.0.1:8080
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT

systemd-analyze verify \
    "$SYSTEMD/nova-core.service" \
    "$SYSTEMD/nova-launcher-web.service" \
    "$SYSTEMD/nova-kiosk.service"

systemctl daemon-reload
systemctl enable nova-core.service
systemctl enable nova-launcher-web.service
systemctl enable nova-kiosk.service

echo "[5/5] Servizi configurati."

echo
echo "Installazione completata."
echo "Riavvia con: reboot"
