import { useState } from "react";

const PATHS = {
  home: "M3 11l9-8 9 8M5 10v10h5v-6h4v6h5V10",
  media: "M7 4l13 8-13 8z",
  store: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  settings: "M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1M15 4v4M9 10v4M17 16v4",
  network: "M2 9a15 15 0 0 1 20 0M5.5 12.5a10 10 0 0 1 13 0M9 16a5 5 0 0 1 6 0M12 19.5h.01",
  app: "M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM3 8h18",
  tv: "M3 6h18v12H3zM8 21h8M10 9l5 3-5 3z",
};

export default function Icon({ name, size = 24 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true">
      <path d={PATHS[name] || PATHS.app} />
    </svg>
  );
}

// Usa public/logos/<slug>.png se esiste, altrimenti un'icona generica.
export function ServiceLogo({ slug, name, src }) {
  const [missing, setMissing] = useState(false);
  if (missing) return <Icon name="tv" />;
  return (
    <img src={src || `/logos/${slug}.png`} alt={name} onError={() => setMissing(true)}
      style={{ width: "100%", height: "100%", objectFit: "contain" }} />
  );
}
