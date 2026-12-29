import os
import sys
import threading
from urllib.parse import urlparse, unquote

for path in (
    "/usr/lib/python3/dist-packages",
    "/usr/lib/python3.13/dist-packages",
):
    if path not in sys.path:
        sys.path.append(path)

os.environ.setdefault("XDG_RUNTIME_DIR", "/run/nova-kiosk")
os.environ.setdefault("WAYLAND_DISPLAY", "wayland-0")

import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst

Gst.init(None)


class NovaMediaPlayer:
    def __init__(self):
        self.lock = threading.RLock()
        self.pipeline = None
        self.source = None
        self.last_error = None
        self.video_linked = False
        self.audio_linked = False

    def _element(self, factory, name):
        element = Gst.ElementFactory.make(factory, name)
        if element is None:
            raise RuntimeError(
                "Componente GStreamer mancante: " + factory
            )
        return element

    def _fullscreen_sink(self, name):
        sink = self._element("waylandsink", name)
        sink.set_property("fullscreen", True)
        return sink

    def open(self, source):
        if not isinstance(source, str) or not source.strip():
            raise ValueError("URL video mancante")

        parsed = urlparse(source.strip())

        if parsed.scheme != "file":
            raise ValueError("Sono supportati file locali")

        filename = unquote(parsed.path)

        if not os.path.isfile(filename):
            raise ValueError("File video non trovato: " + filename)

        extension = os.path.splitext(filename)[1].lower()

        with self.lock:
            self._destroy()
            self.last_error = None
            self.source = source
            self.video_linked = False
            self.audio_linked = False

            pipeline = Gst.Pipeline.new("nova-media-player")
            filesrc = self._element("filesrc", "source")
            filesrc.set_property("location", filename)
            pipeline.add(filesrc)

            if extension in (".mp4", ".m4v", ".mov"):
                self._build_mp4(pipeline, filesrc)
            else:
                self._build_h264(pipeline, filesrc)

            self.pipeline = pipeline

            result = pipeline.set_state(Gst.State.PAUSED)

            if result == Gst.StateChangeReturn.FAILURE:
                self._destroy()
                raise RuntimeError("Apertura video non riuscita")

            return self.status()

    def _build_h264(self, pipeline, filesrc):
        elements = [
            self._element("h264parse", "parser"),
            self._element("capsfilter", "caps"),
            self._element("v4l2slh264dec", "decoder"),
            self._element("videoconvert", "converter"),
            self._fullscreen_sink("display"),
        ]

        elements[1].set_property(
            "caps",
            Gst.Caps.from_string(
                "video/x-h264,stream-format=byte-stream,alignment=au"
            )
        )

        for element in elements:
            pipeline.add(element)

        if not filesrc.link(elements[0]):
            raise RuntimeError("Collegamento sorgente H.264 non riuscito")

        for first, second in zip(elements, elements[1:]):
            if not first.link(second):
                raise RuntimeError("Collegamento pipeline H.264 non riuscito")

        self.video_linked = True

    def _build_mp4(self, pipeline, filesrc):
        demux = self._element("qtdemux", "demux")
        pipeline.add(demux)

        if not filesrc.link(demux):
            raise RuntimeError("Collegamento MP4 non riuscito")

        video = [
            self._element("queue", "video-queue"),
            self._element("h264parse", "video-parser"),
            self._element("v4l2slh264dec", "video-decoder"),
            self._element("videoconvert", "video-converter"),
            self._fullscreen_sink("video-display"),
        ]

        audio = [
            self._element("queue", "audio-queue"),
            self._element("aacparse", "audio-parser"),
            self._element("avdec_aac", "audio-decoder"),
            self._element("audioconvert", "audio-converter"),
            self._element("audioresample", "audio-resample"),
            self._element("autoaudiosink", "audio-output"),
        ]

        for element in video + audio:
            pipeline.add(element)

        for chain in (video, audio):
            for first, second in zip(chain, chain[1:]):
                if not first.link(second):
                    raise RuntimeError(
                        "Collegamento pipeline MP4 non riuscito"
                    )

        demux.connect("pad-added", self._on_mp4_pad)

    def _on_mp4_pad(self, demux, pad):
        with self.lock:
            if self.pipeline is None:
                return

            caps = pad.get_current_caps()
            if caps is None:
                caps = pad.query_caps(None)

            if caps is None or caps.get_size() == 0:
                return

            media_type = caps.to_string().split(',', 1)[0].strip()

            if media_type == "video/x-h264" and not self.video_linked:
                target = self.pipeline.get_by_name("video-queue")
                self.video_linked = True

            elif media_type == "audio/mpeg" and not self.audio_linked:
                target = self.pipeline.get_by_name("audio-queue")
                self.audio_linked = True

            else:
                # Ignora tracce PNG e altri stream non supportati.
                return

            result = pad.link(target.get_static_pad("sink"))

            if result != Gst.PadLinkReturn.OK:
                self.last_error = (
                    "Collegamento traccia " + media_type +
                    " non riuscito: " + str(result)
                )

    def _poll_bus(self):
        if self.pipeline is None:
            return

        bus = self.pipeline.get_bus()

        while True:
            message = bus.pop()

            if message is None:
                break

            if message.type == Gst.MessageType.ERROR:
                error, debug = message.parse_error()
                self.last_error = str(error)

            elif message.type == Gst.MessageType.EOS:
                self.pipeline.set_state(Gst.State.READY)

    def play(self):
        with self.lock:
            self._require_player()

            result = self.pipeline.set_state(Gst.State.PLAYING)

            if result == Gst.StateChangeReturn.FAILURE:
                raise RuntimeError("Avvio riproduzione non riuscito")

            return self.status()

    def pause(self):
        with self.lock:
            self._require_player()
            self.pipeline.set_state(Gst.State.PAUSED)
            return self.status()

    def stop(self):
        with self.lock:
            self._require_player()
            self.close()
            return self.status()

    def seek(self, seconds):
        with self.lock:
            self._require_player()

            seconds = float(seconds)

            if seconds < 0:
                raise ValueError("Posizione non valida")

            result = self.pipeline.seek_simple(
                Gst.Format.TIME,
                Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
                int(seconds * Gst.SECOND)
            )

            if not result:
                raise RuntimeError("Seek non supportato")

            self.pipeline.get_state(3 * Gst.SECOND)
            return self.status()

    def status(self):
        with self.lock:
            if self.pipeline is None:
                return {
                    "state": "stopped",
                    "source": None,
                    "position": 0,
                    "duration": 0,
                    "error": self.last_error
                }

            self._poll_bus()

            _, state, _ = self.pipeline.get_state(0)

            states = {
                Gst.State.NULL: "stopped",
                Gst.State.READY: "stopped",
                Gst.State.PAUSED: "paused",
                Gst.State.PLAYING: "playing"
            }

            position_ok, position = self.pipeline.query_position(
                Gst.Format.TIME
            )

            duration_ok, duration = self.pipeline.query_duration(
                Gst.Format.TIME
            )

            return {
                "state": states.get(state, "loading"),
                "source": self.source,
                "position": position / Gst.SECOND if position_ok else 0,
                "duration": duration / Gst.SECOND if duration_ok else 0,
                "error": self.last_error
            }

    def _require_player(self):
        if self.pipeline is None:
            raise RuntimeError("Nessun video aperto")

    def _destroy(self):
        if self.pipeline is not None:
            self.pipeline.set_state(Gst.State.NULL)
            self.pipeline = None

    def close(self):
        with self.lock:
            self._destroy()
            self.source = None


player = NovaMediaPlayer()
