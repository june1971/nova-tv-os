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

  return function destroy() {
    target.removeEventListener("keydown", handleKeyDown);
  };
}
