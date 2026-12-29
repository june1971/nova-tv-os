import os
import glob
import time
import select
import struct
import threading
import queue

DEVICE = "/dev/input/by-path/platform-ir-receiver-event"

KEY_MAP = {
    103: "UP",
    108: "DOWN",
    105: "LEFT",
    106: "RIGHT",
    352: "ENTER",
    158: "BACK",
    102: "HOME",
    164: "PLAY_PAUSE",
    166: "STOP",
    207: "PLAY",
    119: "PAUSE",
}

EVENT_FORMAT = struct.Struct("@llHHI")


class NovaRemoteInput:
    def __init__(self):
        self.subscribers = []
        self.lock = threading.Lock()
        self.thread = None
        self.running = False
        self.last_error = None

    def subscribe(self):
        channel = queue.Queue(maxsize=64)

        with self.lock:
            self.subscribers.append(channel)

        self.start()

        return channel

    def unsubscribe(self, channel):
        with self.lock:
            if channel in self.subscribers:
                self.subscribers.remove(channel)

    def publish(self, event):
        with self.lock:
            subscribers = list(self.subscribers)

        for channel in subscribers:
            try:
                channel.put_nowait(event)
            except queue.Full:
                try:
                    channel.get_nowait()
                    channel.put_nowait(event)
                except queue.Empty:
                    pass

    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive():
                return

            self.running = True
            self.thread = threading.Thread(
                target=self._read_loop,
                daemon=True,
                name="nova-remote-input"
            )
            self.thread.start()

    def _read_loop(self):
        while self.running:
            fd = None

            try:
                if not os.path.exists(DEVICE):
                    raise OSError("Dispositivo non trovato: " + DEVICE)

                fd = os.open(DEVICE, os.O_RDONLY | os.O_NONBLOCK)

                while self.running:
                    readable, _, _ = select.select([fd], [], [], 1.0)

                    if not readable:
                        continue

                    data = os.read(fd, EVENT_FORMAT.size * 32)

                    for offset in range(
                        0,
                        len(data) - EVENT_FORMAT.size + 1,
                        EVENT_FORMAT.size
                    ):
                        _, _, event_type, code, value = (
                            EVENT_FORMAT.unpack_from(data, offset)
                        )

                        # EV_KEY: 1 = pressione, 2 = ripetizione.
                        if event_type != 1 or value not in (1, 2):
                            continue

                        key = KEY_MAP.get(code)

                        if key:
                            self.publish({
                                "key": key,
                                "code": code,
                                "repeat": value == 2,
                                "timestamp": time.time()
                            })

            except OSError as error:
                self.last_error = str(error)
                time.sleep(2)

            finally:
                if fd is not None:
                    os.close(fd)


remote_input = NovaRemoteInput()
