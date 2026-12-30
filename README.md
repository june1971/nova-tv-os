# Nova TV OS
## Installation, Configuration and Recovery Guide

**Target hardware:** Khadas Edge-V Pro (Rockchip RK3399, ARM64)  
**Operating system:** Debian ARM64  
**Storage:** microSD  
**Project:** Nova TV OS  
**Repository:** https://github.com/june1971/nova-tv-os.git

---

# 1. Project overview

Nova TV OS is an open-source Smart TV operating system designed for ARM64 hardware.

Its architecture includes:

- Nova Core: system services and REST APIs.
- Nova Launcher: television home screen.
- Nova UI SDK: TV interface, focus management and remote navigation.
- Nova Media SDK: video and audio playback.
- Nova Remote Input: hardware remote-control input.
- Nova Package Manager: application installation and removal.
- Nova App Store: application discovery and distribution (planned).
- Nova App Repository: remote application repository (planned).

# 2. Hardware requirements

- Khadas Edge-V Pro.
- Rockchip RK3399.
- ARM64 Debian installation.
- HDMI-connected television.
- USB or compatible remote-control device.
- Network connection.
- microSD card.

# 3. Base system preparation

Update Debian:

```bash
sudo apt update
sudo apt upgrade -y
```

Install the required development and multimedia packages:

```bash
sudo apt install -y \
  git \
  curl \
  wget \
  python3 \
  python3-venv \
  python3-pip \
  python3-gi \
  python3-gst-1.0 \
  gir1.2-gstreamer-1.0 \
  gir1.2-gst-plugins-base1.0 \
  gstreamer1.0-tools \
  gstreamer1.0-plugins-base \
  gstreamer1.0-plugins-good \
  gstreamer1.0-plugins-bad \
  gstreamer1.0-libav \
  ffmpeg \
  v4l-utils \
  chromium
```

# 4. Download Nova TV OS

```bash
sudo mkdir -p /opt/nova-tv-os

sudo chown "$USER":"$USER" /opt/nova-tv-os

git clone \
  https://github.com/june1971/nova-tv-os.git \
  /opt/nova-tv-os
```

Enter the project directory:

```bash
cd /opt/nova-tv-os
```

# 5. Nova Core

Nova Core provides the system APIs.

The service listens on:

```text
127.0.0.1:8090
```

Create the Python environment:

```bash
cd /opt/nova-tv-os

python3 -m venv --system-site-packages \
  system/core/venv
```

Install the Python dependencies defined by the project.

Start the system service:

```bash
sudo systemctl enable nova-core
sudo systemctl restart nova-core
```

Verify:

```bash
sudo systemctl status nova-core
```

Test the API:

```bash
curl http://127.0.0.1:8090/api/status
```

# 6. Nova Launcher

The launcher is the main television interface.

Expected location:

```text
/opt/nova-tv-os/launcher/nova-launcher
```

Install its dependencies:

```bash
cd /opt/nova-tv-os/launcher/nova-launcher

npm install
```

Build the interface:

```bash
npm run build
```

The production files are generated in:

```text
dist/
```

The kiosk environment uses Cage and Chromium.

# 7. Nova UI SDK

The UI SDK provides:

- Remote-control key normalization.
- Focus management.
- Navigation.
- Application bridge.
- Media interface.

Expected SDK modules:

```text
system/sdk/ui/
├── index.js
├── remote.js
├── focus.js
├── navigation.js
├── app-bridge.js
└── media.js
```

The SDK is exposed through Nova Core under:

```text
/sdk/ui/
```

# 8. Nova Remote Input

The remote input service reads hardware events from Linux input devices.

Test the device:

```bash
ls -l /dev/input/event*
```

The tested remote-control device on the development system was:

```text
/dev/input/event6
```

The remote input module is:

```text
system/sdk/input/remote_input.py
```

Nova Core exposes:

```text
GET /api/remote/status
GET /api/remote/events
```

The events endpoint uses Server-Sent Events (SSE).

Check the service:

```bash
curl http://127.0.0.1:8090/api/remote/status
```

Expected example:

```json
{
  "device": "/dev/input/event6",
  "error": null,
  "running": true
}
```

The device path must be verified on each installation.

# 9. Nova Media SDK

Nova Media SDK uses GStreamer for multimedia playback.

Verified hardware decoder:

```text
v4l2slh264dec
```

Test GStreamer:

```bash
gst-inspect-1.0 v4l2slh264dec
```

The tested hardware decoder uses the RK3399 V4L2 stateless decoder.

Verified playback capabilities:

- H.264 video decoding.
- 1080p H.264 High Profile MP4 playback.
- AAC-LC audio decoding.
- Audio output through GStreamer.
- Playback, pause, stop and seek through Nova Core APIs.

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
curl -X POST \
  http://127.0.0.1:8090/api/media/play
```

Check playback:

```bash
curl http://127.0.0.1:8090/api/media/status
```

Stop playback:

```bash
curl -X POST \
  http://127.0.0.1:8090/api/media/stop
```

**Important:** the current GStreamer Wayland video surface is not yet fully integrated with the Chromium launcher controls. A complete embedded video player interface is still required.

# 10. Nova Package Manager

Nova Package Manager manages application packages.

Its source is:

```text
system/package-manager/nova_pkg.py
```

The package manager supports signed ZIP application packages and maintains an installed application registry.

A complete remote application repository and publishing workflow are still planned.

# 11. Nova App Store and remote repository

The planned central server is:

```text
https://newserver.ddns.net/nova/
```

The future server architecture will provide:

- Application catalog.
- Application metadata.
- Icons and banners.
- Application package downloads.
- Version management.
- Digital signature verification.
- Developer portal.
- SDK downloads.

The App Store interface will communicate with the remote repository through an API.

# 12. System verification

Check Nova Core:

```bash
systemctl is-active nova-core
```

Check the remote input service:

```bash
curl -s http://127.0.0.1:8090/api/remote/status
```

Check the SDK:

```bash
curl -I http://127.0.0.1:8090/sdk/ui/index.js
```

Check the hardware decoder:

```bash
gst-inspect-1.0 v4l2slh264dec
```

Check the launcher build:

```bash
cd /opt/nova-tv-os/launcher/nova-launcher
npm run build
```

# 13. Development workflow

All new features must follow this workflow:

1. Develop directly on the Khadas microSD Debian installation.
2. Test the feature on the actual television.
3. Fix any issues.
4. Confirm the feature works.
5. Commit and push the verified implementation to GitHub.

Do not deploy untested modifications to the main repository.

Do not modify the eMMC during development.

# 14. Project roadmap

- [x] Nova Core baseline.
- [x] Nova UI SDK initial modules.
- [x] Hardware remote input service.
- [x] Remote-control integration with HOME.
- [x] RK3399 H.264 hardware decoding test.
- [x] 1080p H.264 and AAC playback test.
- [x] Media API playback, pause, stop and seek tests.
- [ ] Embedded video player interface.
- [ ] Complete Nova Media SDK.
- [ ] Complete application manifest specification.
- [ ] Complete Nova App Store.
- [ ] Remote Nova App Repository.
- [ ] Developer Portal.
- [ ] Buildroot integration.
- [ ] Production image for Khadas Edge-V Pro.

---

**Nova TV OS — Open Source Smart TV Platform**
