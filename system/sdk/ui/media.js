export function createNovaMedia(element) {
  if (!element || typeof element.play !== "function") {
    throw new TypeError("Nova Media richiede un elemento HTMLMediaElement.");
  }

  async function open(source, options = {}) {
    const url = typeof source === "string" ? source : source?.src;
    if (typeof url !== "string" || !url.trim()) {
      throw new TypeError("Sorgente multimediale non valida.");
    }

    if (options.preload) element.preload = options.preload;
    if (options.poster) element.poster = options.poster;
    if (options.crossOrigin) element.crossOrigin = options.crossOrigin;
    if (typeof options.muted === "boolean") element.muted = options.muted;
    if (Number.isFinite(options.volume)) {
      element.volume = Math.max(0, Math.min(1, options.volume));
    }
    if (Number.isFinite(options.playbackRate)) {
      element.playbackRate = options.playbackRate;
    }

    element.src = url;
    element.load();

    if (options.autoplay) await element.play();
    return getStatus();
  }

  function play() {
    return element.play();
  }

  function pause() {
    element.pause();
    return getStatus();
  }

  function stop() {
    element.pause();
    try { element.currentTime = 0; } catch {}
    return getStatus();
  }

  function seek(position) {
    if (!Number.isFinite(position) || position < 0) {
      throw new TypeError("La posizione deve essere un numero positivo.");
    }
    const duration = element.duration;
    element.currentTime = Number.isFinite(duration)
      ? Math.min(position, duration)
      : position;
    return getStatus();
  }

  function getStatus() {
    return {
      source: element.currentSrc || element.src || "",
      currentTime: element.currentTime || 0,
      duration: Number.isFinite(element.duration) ? element.duration : null,
      paused: element.paused,
      ended: element.ended,
      readyState: element.readyState,
      volume: element.volume,
      muted: element.muted,
      playbackRate: element.playbackRate,
      error: element.error
        ? { code: element.error.code, message: element.error.message || "" }
        : null
    };
  }

  function getAudioTracks() {
    return Array.from(element.audioTracks || []).map((track, index) => ({
      id: String(track.id || index),
      label: track.label || "",
      language: track.language || "",
      enabled: Boolean(track.enabled)
    }));
  }

  function selectAudioTrack(id) {
    const tracks = element.audioTracks;
    if (!tracks) throw new Error("Selezione tracce audio non supportata dal browser.");

    const selected = Array.from(tracks).findIndex(
      (track, index) => String(track.id || index) === String(id)
    );
    if (selected < 0) throw new Error("Traccia audio non trovata.");

    Array.from(tracks).forEach((track, index) => {
      track.enabled = index === selected;
    });
    return getAudioTracks();
  }

  function getSubtitles() {
    return Array.from(element.textTracks || [])
      .map((track, index) => ({
        id: String(track.id || index),
        kind: track.kind,
        label: track.label || "",
        language: track.language || "",
        mode: track.mode
      }))
      .filter(track => ["subtitles", "captions"].includes(track.kind));
  }

  function selectSubtitle(id) {
    const tracks = Array.from(element.textTracks || []);
    if (id !== null && id !== "off" &&
        !tracks.some((track, index) =>
          String(track.id || index) === String(id) &&
          ["subtitles", "captions"].includes(track.kind))) {
      throw new Error("Sottotitolo non trovato.");
    }

    tracks.forEach((track, index) => {
      const selected = id !== null && id !== "off" &&
        String(track.id || index) === String(id);
      if (["subtitles", "captions"].includes(track.kind)) {
        track.mode = selected ? "showing" : "disabled";
      }
    });
    return getSubtitles();
  }

  return {
    open, play, pause, stop, seek, getStatus,
    getAudioTracks, selectAudioTrack,
    getSubtitles, selectSubtitle
  };
}
