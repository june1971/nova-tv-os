# Nova TV OS

Open-source Smart TV operating system for ARM64 devices.

**Target hardware:** Khadas Edge-V Pro
**SoC:** Rockchip RK3399
**Architecture:** ARM64
**Base OS:** Debian
**Repository:** https://github.com/june1971/nova-tv-os

## 1. Project overview

Nova TV OS is an open-source Smart TV platform designed to provide an
operating system and SDK for television applications.

Main components:

- Nova Core: system services and REST APIs.
- Nova Launcher: television home screen.
- Nova UI SDK: TV interface, focus and navigation.
- Nova Remote Input: Linux remote-control input.
- Nova Media SDK: multimedia playback through GStreamer.
- Nova Package Manager: application package management.
- Nova App Store: planned application discovery and distribution.
- Nova Developer Portal: planned application development environment.

## 2. Hardware requirements

- Khadas Edge-V Pro (RK3399).
- ARM64 Debian installation.
- HDMI-connected television.
- microSD card.
- Network connection.
- Compatible remote-control input device.

The current development and hardware validation target is the Khadas Edge-V Pro.

## 3. Fresh installation and recovery

This procedure is intended for a fresh Debian installation or recovery
after replacing the microSD card.

### Step 1: Prepare Debian

Install Debian ARM64 on the microSD card and boot the Khadas.

Connect to the network and open a terminal.

Update the system:

```bash
sudo apt update
sudo apt upgrade -y
```

Install Git:

```bash
sudo apt install -y git
```

### Step 2: Download Nova TV OS

Create the project directory:

```bash
sudo mkdir -p /opt/nova-tv-os
sudo chown "$USER":"$USER" /opt/nova-tv-os
```

Clone the official repository:

```bash
git clone \
  https://github.com/june1971/nova-tv-os.git \
  /opt/nova-tv-os
```

Enter the project:

```bash
cd /opt/nova-tv-os
```

### Step 3: Run the installer

Run the official Debian installer as root:

```bash
sudo bash scripts/install-debian.sh
```

The installer:

1. Installs the Debian dependencies.
2. Installs Python and GStreamer integration.
3. Creates the Python virtual environment.
4. Builds the Nova Launcher.
5. Installs the systemd service definitions from system/services/.
6. Checks the service configurations.
7. Enables automatic startup.

### Step 4: Reboot

```bash
sudo reboot
```

After reboot, the system is configured to start:

- seatd: Wayland seat management.
- Nova Core: system API and services.
- Nova Server: local Launcher HTTP server.
- Nova Kiosk: Cage graphical compositor and Chromium in kiosk mode.

The Launcher is served locally at:

```text
http://127.0.0.1:8080
```

Nova Core listens at:

```text
http://127.0.0.1:8090
```

## 4. Repository structure

```text
nova-tv-os/
├── launcher/
│   └── nova-launcher/
│       ├── src/
│       ├── public/
│       └── package.json
├── scripts/
│   └── install-debian.sh
├── system/
│   ├── core/
│   │   ├── nova_core.py
│   │   └── data/
│   ├── package-manager/
│   │   ├── nova_pkg.py
│   │   ├── data/
│   │   └── keys/
│   ├── sdk/
│   │   ├── docs/
│   │   ├── input/
│   │   ├── media/
│   │   └── ui/
│   └── services/
│       ├── nova-core.service
│       ├── nova-server.service
│       └── nova-kiosk.service
└── README.md
```

## 5. Nova Core

Nova Core provides system REST APIs.

Main service:

```text
system/core/nova_core.py
```

Service definition:

```text
system/services/nova-core.service
```

API address:

```text
http://127.0.0.1:8090
```

Useful endpoints:

```text
GET /api/status
GET /api/system
GET /api/apps
GET /api/remote/status
GET /api/remote/events
GET /api/media/status
```

Check the service:

```bash
systemctl status nova-core
```

Check the API:

```bash
curl http://127.0.0.1:8090/api/status
```

## 6. Nova Launcher

Nova Launcher provides the television home screen.

Source:

```text
launcher/nova-launcher/
```

The application is built using React and Vite.

Build manually:

```bash
cd /opt/nova-tv-os/launcher/nova-launcher
npm install
npm run build
```

Production output:

```text
launcher/nova-launcher/dist/
```

The graphical environment uses:

- Cage: Wayland kiosk compositor.
- Chromium: browser in kiosk mode.
- Nova Server: local HTTP server on port 8080.

## 7. Nova UI SDK

Source:

```text
system/sdk/ui/
```

Available modules:

- remote.js: remote-control input integration.
- focus.js: focus management.
- navigation.js: TV navigation.
- app-bridge.js: application communication.
- media.js: HTML media interface.
- index.js: SDK exports.

Nova Core exposes SDK resources under:

```text
/sdk/ui/
```

## 8. Nova Remote Input

Source:

```text
system/sdk/input/remote_input.py
```

The input module reads Linux input events and distributes remote-control
events through Server-Sent Events.

API:

```text
GET /api/remote/status
GET /api/remote/events
```

Check remote input:

```bash
curl http://127.0.0.1:8090/api/remote/status
```

The input device path depends on the hardware and Debian configuration.
The verified development device path is `/dev/input/by-path/platform-ir-receiver-event`.

Verify available devices:

```bash
ls -l /dev/input/by-path/
```

## 9. Nova Media SDK

Nova Media SDK uses GStreamer.

Sources:

```text
system/sdk/media/
```

Main components:

- player.py
- gstreamer.js

Verified on the development hardware:

- RK3399 H.264 V4L2 stateless decoding.
- 1080p H.264 High Profile MP4 playback.
- AAC-LC audio decoding.
- Playback, pause, stop and seek through Nova Core APIs.

Hardware decoder:

```text
v4l2slh264dec
```

Check decoder availability:

```bash
gst-inspect-1.0 v4l2slh264dec
```

Media API:

```text
POST /api/media/open
POST /api/media/play
POST /api/media/pause
POST /api/media/stop
POST /api/media/seek
GET  /api/media/status
```

Example:

```bash
curl -X POST \
  http://127.0.0.1:8090/api/media/open \
  -H "Content-Type: application/json" \
  -d '{"url":"file:///path/to/video.mp4"}'
```

Start playback:

```bash
curl -X POST http://127.0.0.1:8090/api/media/play
```

Stop playback:

```bash
curl -X POST http://127.0.0.1:8090/api/media/stop
```

**Current limitation:** the GStreamer Wayland video surface is not yet
fully integrated with Chromium launcher controls. The embedded player
interface remains under development.

## 10. Nova Package Manager

Source:

```text
system/package-manager/nova_pkg.py
```

The package manager supports signed ZIP application packages and
maintains an installed application registry.

A complete remote repository and developer publishing workflow
are planned.

## 11. System services

Service definitions are versioned in:

```text
system/services/
```

Available services:

| Service | Function |
|---|---|
| nova-core.service | Nova Core API |
| nova-server.service | Launcher HTTP server |
| nova-kiosk.service | Cage and Chromium |
| seatd.service | Wayland seat management |

Check services:

```bash
systemctl status nova-core
systemctl status nova-server
systemctl status nova-kiosk
systemctl status seatd
```

Check automatic startup:

```bash
systemctl is-enabled nova-core
systemctl is-enabled nova-server
systemctl is-enabled nova-kiosk
systemctl is-enabled seatd
```

## 12. System verification

Check Nova Core:

```bash
curl http://127.0.0.1:8090/api/status
```

Check remote input:

```bash
curl http://127.0.0.1:8090/api/remote/status
```

Check UI SDK:

```bash
curl -I http://127.0.0.1:8090/sdk/ui/index.js
```

Check hardware decoder:

```bash
gst-inspect-1.0 v4l2slh264dec
```

Check Launcher:

```bash
curl -I http://127.0.0.1:8080/
```

## 13. Development workflow

The official development workflow is:

1. Develop on the Khadas Debian microSD installation.
2. Test components on the actual television.
3. Fix and validate changes.
4. Commit verified changes.
5. Push to GitHub.

GitHub is the official source repository and recovery reference.

Do not publish untested modifications.

Do not modify the eMMC during development.

## 14. Roadmap

- [x] Nova Core initial implementation.
- [x] Nova UI SDK initial modules.
- [x] Remote input integration with HOME.
- [x] RK3399 H.264 hardware decoding test.
- [x] 1080p H.264 and AAC playback test.
- [x] Media API playback, pause, stop and seek tests.
- [x] Debian installation script.
- [x] Systemd service definitions.
- [ ] Embedded video player interface.
- [ ] Complete Nova Media SDK.
- [ ] Application manifest specification.
- [ ] Nova App Store.
- [ ] Remote application repository.
- [ ] Developer Portal.
- [ ] Buildroot integration.
- [ ] Production image for Khadas Edge-V Pro.

---

**Nova TV OS — Open Source Smart TV Platform**
