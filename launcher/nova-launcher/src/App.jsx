import { useState, useEffect, useRef } from "react";
import "./App.css";
import MediaLibrary from "./MediaPlayer.jsx";
import { createRemoteController } from "./sdk/ui/remote.js";
import Icon, { ServiceLogo } from "./Icons.jsx";
import { navigate } from "./sdk/ui/navigation.js";

const sections = [
  { name: "Home", icon: "home" },
  { name: "Media", icon: "media" },
  { name: "App Store", icon: "store" },
  { name: "Impostazioni", icon: "settings" },
];

const apps = [
  { name: "Media", description: "Film, serie e video", icon: "media" },
  { name: "App Store", description: "Scopri applicazioni", icon: "store" },
  { name: "Impostazioni", description: "Personalizza Nova TV", icon: "settings" },
];

export default function App() {
  const [section, setSection] = useState(0);
  const [selected, setSelected] = useState(0);
  const [time, setTime] = useState(new Date());
  const [runningApp, setRunningApp] = useState(null);
  const iframeRef = useRef(null);

  useEffect(() => {
    const timer = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const lastKey = useRef({});
  const playerKeys = useRef(null);

  useEffect(() => {
    function handleKey(e) {
      if (runningApp && (e.key === "Escape" || e.key === "Backspace")) {
        e.preventDefault();
        e.stopPropagation();
        setRunningApp(null);
        return;
      }

      // Quando un'app è aperta, le frecce e OK appartengono all'app.
      if (runningApp) return;

      // Lo stesso tasto può arrivare sia da Chromium sia dal server:
      // la copia ricevuta entro 150 ms dall'altra fonte viene ignorata.
      const source = e.isTrusted ? "browser" : "server";
      const now = performance.now();
      const last = lastKey.current;
      if (last.key === e.key && last.source !== source && now - last.time < 150) {
        e.preventDefault();
        return;
      }
      lastKey.current = { key: e.key, source, time: now };

      // Con il player aperto i tasti vanno al player.
      if (playerKeys.current) {
        e.preventDefault();
        playerKeys.current(e.key);
        return;
      }

      // Un evento creato da codice non preme il pulsante da solo.
      if (e.key === "Enter" && !e.isTrusted) {
        document.activeElement?.click();
      }

      // Frecce: spostano il focus su qualsiasi pulsante visibile.
      // INVIO attiva il pulsante selezionato (comportamento del browser).
      const direction = {
        ArrowUp: "UP",
        ArrowDown: "DOWN",
        ArrowLeft: "LEFT",
        ArrowRight: "RIGHT",
      }[e.key];

      if (direction) {
        e.preventDefault();

        // Nella riga delle app installate, destra e sinistra seguono l'ordine.
        const tile = document.activeElement;
        const inRow = tile?.classList.contains("installed-tile");
        const next = inRow && direction === "RIGHT" ? tile.nextElementSibling
          : inRow && direction === "LEFT" ? tile.previousElementSibling
          : null;

        if (next) next.focus({ preventScroll: true });
        else if (!(inRow && direction === "RIGHT")) navigate(direction);

        document.activeElement?.scrollIntoView({ block: "nearest", inline: "nearest", behavior: "smooth" });
      }
      if (e.key === "Escape" || e.key === "Backspace") {
        setSection(0);
      }
    }

    window.addEventListener("keydown", handleKey);

    // Input remoto indipendente dal focus di Chromium.
    const remoteTarget = new EventTarget();

    const destroyRemote = createRemoteController((key) => {
      const keyMap = {
        UP: "ArrowUp",
        DOWN: "ArrowDown",
        LEFT: "ArrowLeft",
        RIGHT: "ArrowRight",
        ENTER: "Enter",
        BACK: "Escape",
        HOME: "Home",
        PLAY: "MediaPlay",
        PAUSE: "MediaPause",
        PLAY_PAUSE: "MediaPlayPause",
        STOP: "MediaStop"
      };

      const browserKey = keyMap[key];
      if (!browserKey) return false;

      window.dispatchEvent(new KeyboardEvent("keydown", {
        key: browserKey,
        bubbles: true,
        cancelable: true
      }));

      return true;
    }, {
      target: remoteTarget,
      systemInput: true,
      remoteUrl: "http://127.0.0.1:8090/api/remote/events"
    });

    return () => {
      window.removeEventListener("keydown", handleKey);
      destroyRemote();
    };
  }, [runningApp]);

  useEffect(() => {
    if (!runningApp) return;

    function handleAppMessage(event) {
      if (event.origin !== "http://127.0.0.1:8090") return;
      if (event.source !== iframeRef.current?.contentWindow) return;

      const message = event.data;

      if (!message || message.namespace !== "nova") return;

      if (message.type === "request-back") {
        setRunningApp(null);
      }
    }

    window.addEventListener("message", handleAppMessage);

    return () => {
      window.removeEventListener("message", handleAppMessage);
    };
  }, [runningApp]);

  const [systemInfo, setSystemInfo] = useState(null);

  const [appCatalog, setAppCatalog] = useState([]);

  const [installedPackages, setInstalledPackages] = useState([]);

  const loadInstalledPackages = async () => {
    try {
      const response = await fetch(
        "http://127.0.0.1:8090/api/package-manager/installed"
      );
      if (!response.ok) throw new Error("Errore API Package Manager");
      const data = await response.json();
      setInstalledPackages(data.installed || []);
    } catch (error) {
      console.error("Errore applicazioni installate:", error);
    }
  };

  useEffect(() => {
    loadInstalledPackages();
    const timer = setInterval(loadInstalledPackages, 5000);
    return () => clearInterval(timer);
  }, []);


const loadAppCatalog = async () => {
  try {
    const response = await fetch(
      "http://127.0.0.1:8090/api/app-manager/catalog"
    );
    const data = await response.json();
    setAppCatalog(data);
  } catch (error) {
    console.error("Errore Nova App Store:", error);
  }
};

useEffect(() => {
  loadAppCatalog();
}, []);

const changeAppStatus = async (appId, installed) => {
  try {
    await fetch(
      `http://127.0.0.1:8090/api/app-manager/${installed ? "uninstall" : "install"}/${appId}`,
      { method: "POST" }
    );

    await loadAppCatalog();
  } catch (error) {
    console.error("Errore gestione applicazione:", error);
  }
};
  
  useEffect(() => {
    const loadSystemInfo = async () => {
      try {
        const response = await fetch("http://127.0.0.1:8090/api/system");
        const data = await response.json();
        setSystemInfo(data);
      } catch (error) {
        console.error(error);
      }
    };

    loadSystemInfo();
    const interval = setInterval(loadSystemInfo, 10000);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="nova-shell">
      <main className="nova-main">
        {runningApp && (
          <div style={{
            position: "fixed",
            inset: 0,
            zIndex: 9999,
            background: "#101827",
            display: "flex",
            flexDirection: "column"
          }}>
            <div style={{
              height: "64px",
              minHeight: "64px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "0 24px",
              background: "#17243a",
              color: "white"
            }}>
              <strong>{runningApp.name}</strong>
              <button onClick={() => setRunningApp(null)}>
                TORNA A NOVA
              </button>
            </div>
            <iframe
              ref={iframeRef}
              title={runningApp.name}
              tabIndex={0}
              onLoad={(event) => event.currentTarget.focus()}
              src={`http://127.0.0.1:8090/installed-apps/${runningApp.id}/`}
              style={{
                flex: 1,
                width: "100%",
                border: 0,
                background: "white"
              }}
            />
          </div>
        )}

        <header className="topbar">
          <nav className="topnav">
            {sections.map((item, index) => (
              <button
                key={item.name}
                className={`menu-item ${section === index ? "active" : ""}`}
                onClick={() => setSection(index)}
              >
                <Icon name={item.icon} size={20} />
                <span>{item.name}</span>
              </button>
            ))}
          </nav>
          <div className="topbar-right">
            <span>● ONLINE</span>
            <span>{time.toLocaleTimeString("it-IT", {
              hour: "2-digit",
              minute: "2-digit"
            })}</span>
          </div>
        </header>

        {section === 0 && (
        <section className="hero">
          <div className="hero-content">
            <div className="eyebrow">BENVENUTO IN NOVA</div>
            <h1>{sections[section].name}</h1>
            <p>
              {section === 0
                ? "Tutto il tuo intrattenimento, in un unico posto."
                : `Benvenuto nella sezione ${sections[section].name}.`}
            </p>
            <div className="hero-tag">NOVA TV OS</div>
          </div>
          <div className="hero-symbol">N</div>
        </section>
        )}

        {section === 1 && <MediaLibrary keysRef={playerKeys} />}

        {section === 2 && (
          <section className="apps-section">
            <div className="section-heading">
              <div>
                <h2>Nova App Store</h2>
                <p>Le applicazioni installate su Nova TV OS</p>
              </div>
              <span>{installedPackages.length} INSTALLATE</span>
            </div>

            <div className="streaming-grid">
              {installedPackages.map(app => (
                <button
                  className="streaming-card"
                  key={app.id}
                  onClick={() => setRunningApp(app)}
                >
                  <div className="streaming-logo">
                    <Icon name="app" />
                  </div>

                  <div>
                    <h3>{app.name}</h3>
                    <p>Versione {app.version}</p>
                    <p>Installata - {app.architecture}</p>
                  </div>

                  <span className="app-arrow">APRI →</span>
                </button>
              ))}

              {installedPackages.length === 0 && (
                <p>Nessuna applicazione installata.</p>
              )}
            </div>
          </section>
        )}

        <section className="apps-section">
          <div className="section-heading">
            <div>
              <h2>Le tue app</h2>
              <p>App installate e streaming</p>
            </div>
          </div>

          <div className="installed-row">
            <button className="installed-tile" onClick={() => setSection(2)}>
              <span className="installed-icon"><Icon name="store" size={36} /></span>
              <span>App Store</span>
            </button>
            {installedPackages.map(app => (
              <button
                className="installed-tile"
                key={app.id}
                onClick={() => setRunningApp(app)}
              >
                <span className="installed-icon">
                  <ServiceLogo
                    slug={app.id}
                    name=""
                    src={`http://127.0.0.1:8090/installed-apps/${app.id}/assets/icon.png`}
                  />
                </span>
                <span>{app.name}</span>
              </button>
            ))}
          </div>
        </section>

        {section === 3 && (
        <section className="apps-section">
          <div className="section-heading">
            <div>
              <h2>Nova System Core</h2>
              <p>Informazioni hardware e sistema operativo</p>
            </div>
            <span>{systemInfo ? "CORE ONLINE" : "CONNESSIONE..."}</span>
          </div>

          {systemInfo && (
            <div className="app-grid">
              <div className="app-card">
                <h3>Dispositivo</h3>
                <p>{systemInfo.hostname}</p>
              </div>

              <div className="app-card">
                <h3>Architettura</h3>
                <p>{systemInfo.architecture}</p>
              </div>

              <div className="app-card">
                <h3>Kernel Linux</h3>
                <p>{systemInfo.kernel}</p>
              </div>

              <div className="app-card">
                <h3>Uptime</h3>
                <p>{Math.floor(Number(systemInfo.uptime))} secondi</p>
              </div>
            </div>
          )}
        </section>
        )}

        <footer className="nova-footer">
          <span>◆ NOVA TV OS</span>
          <span>Frecce per navigare · INVIO per selezionare</span>
        </footer>
      </main>
    </div>
  );
}
