import { useEffect, useRef, useState } from "react";

const API = "http://127.0.0.1:8090";
const BUTTONS = ["-30s", "Play/Pausa", "Stop", "+30s"];
const clock = s => new Date((s || 0) * 1000).toISOString().slice(11, 19);

function Player({ file, onClose, keysRef }) {
  const video = useRef(null);
  const timer = useRef(null);
  const [visible, setVisible] = useState(true);
  const [index, setIndex] = useState(1);
  const [time, setTime] = useState([0, 0]);

  function show() {
    setVisible(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => {
      if (video.current && !video.current.paused) setVisible(false);
    }, 4000);
  }

  const toggle = () => video.current.paused ? video.current.play() : video.current.pause();
  const jump = s => { video.current.currentTime += s; };
  const run = i => [() => jump(-30), toggle, onClose, () => jump(30)][i]();

  useEffect(() => {
    keysRef.current = key => {
      if (key === "Escape" || key === "Backspace" || key === "MediaStop") return onClose();
      if (key === "MediaPlayPause") toggle();
      else if (key === "MediaPlay") video.current.play();
      else if (key === "MediaPause") video.current.pause();
      else if (key === "ArrowLeft") visible ? setIndex(i => Math.max(0, i - 1)) : jump(-10);
      else if (key === "ArrowRight") visible ? setIndex(i => Math.min(3, i + 1)) : jump(10);
      else if (key === "Enter") visible ? run(index) : toggle();
      show();
    };
    return () => { keysRef.current = null; };
  });

  useEffect(() => {
    show();
    return () => clearTimeout(timer.current);
  }, []);

  return (
    <div className="player">
      <video ref={video} src={`${API}/media-files/${encodeURIComponent(file)}`} autoPlay
        onTimeUpdate={e => setTime([e.target.currentTime, e.target.duration || 0])}
        onPause={() => setVisible(true)} onPlay={show} onEnded={onClose} />
      {visible && (
        <div className="player-bar">
          <strong>{file}</strong>
          <progress value={time[0]} max={time[1] || 1} />
          <span>{clock(time[0])} / {clock(time[1])}</span>
          <div>
            {BUTTONS.map((label, i) => (
              <button key={label} className={i === index ? "on" : ""} onClick={() => run(i)}>
                {label}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default function MediaLibrary({ keysRef }) {
  const [files, setFiles] = useState([]);
  const [current, setCurrent] = useState(null);

  useEffect(() => {
    fetch(`${API}/api/library`).then(r => r.json()).then(setFiles).catch(() => setFiles([]));
  }, []);

  return (
    <section className="apps-section">
      <h2>I tuoi video</h2>
      <div className="streaming-grid">
        {files.map(f => (
          <button className="streaming-card" key={f} onClick={() => setCurrent(f)}>{f}</button>
        ))}
        {files.length === 0 && <p>Nessun video nella cartella media.</p>}
      </div>
      {current && <Player file={current} keysRef={keysRef} onClose={() => setCurrent(null)} />}
    </section>
  );
}
