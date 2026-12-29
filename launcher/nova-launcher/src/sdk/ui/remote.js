const KEY_MAP = {
  ArrowUp: "UP",
  ArrowDown: "DOWN",
  ArrowLeft: "LEFT",
  ArrowRight: "RIGHT",
  Enter: "ENTER",
  " ": "ENTER",
  Escape: "BACK",
  Backspace: "BACK",
  GoBack: "BACK",
  BrowserBack: "BACK",
  Home: "HOME",
  GoHome: "HOME",
  MediaPlay: "PLAY",
  MediaPause: "PAUSE",
  MediaPlayPause: "PLAY_PAUSE",
  MediaStop: "STOP"
};

export function normalizeRemoteKey(event) {
  return KEY_MAP[event.key] || null;
}

export function createRemoteController(onKey, options = {}) {
  const target = options.target || window;
  const preventDefault = options.preventDefault ?? true;

  function handleKeyDown(event) {
    const key = normalizeRemoteKey(event);
    if (!key) return;

    const handled = onKey(key, event);

    if (handled === true && preventDefault) {
      event.preventDefault();
    }
  }

  target.addEventListener("keydown", handleKeyDown);

  let eventSource = null;

  if (options.systemInput === true) {
    const url = options.remoteUrl ||
      "http://127.0.0.1:8090/api/remote/events";

    eventSource = new EventSource(url);

    eventSource.onmessage = (message) => {
      try {
        const data = JSON.parse(message.data);
        if (!data.key) return;

        onKey(data.key, {
          type: "system-remote",
          code: data.code,
          repeat: data.repeat,
          timestamp: data.timestamp
        });
      } catch (error) {
        console.error("Nova Remote Input:", error);
      }
    };

    eventSource.onerror = () => {
      console.warn("Nova Remote Input: riconnessione in corso");
    };
  }

  return function destroy() {
    target.removeEventListener("keydown", handleKeyDown);

    if (eventSource) {
      eventSource.close();
      eventSource = null;
    }
  };
}
