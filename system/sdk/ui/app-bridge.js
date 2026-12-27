const PARENT_ORIGIN = "http://127.0.0.1:8080";

export function createNovaAppBridge(handlers = {}) {
  if (window.parent === window) {
    return {
      isEmbedded: false,
      destroy() {}
    };
  }

  function send(type, payload = {}) {
    window.parent.postMessage(
      { namespace: "nova", type, payload },
      PARENT_ORIGIN
    );
  }

  function handleMessage(event) {
    if (event.origin !== PARENT_ORIGIN) return;
    if (event.source !== window.parent) return;

    const message = event.data;

    if (!message || message.namespace !== "nova") return;

    if (message.type === "remote-key") {
      handlers.onRemoteKey?.(message.payload?.key);
    }

    if (message.type === "back") {
      handlers.onBack?.();
    }
  }

  window.addEventListener("message", handleMessage);

  send("app-ready");

  return {
    isEmbedded: true,

    requestBack() {
      send("request-back");
    },

    destroy() {
      window.removeEventListener("message", handleMessage);
    }
  };
}
