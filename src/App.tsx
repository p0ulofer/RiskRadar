import { useState, type ReactNode } from "react";

type IconName =
  | "map"
  | "near"
  | "settings"
  | "search"
  | "filter"
  | "target"
  | "layers"
  | "refresh"
  | "alert"
  | "car"
  | "roadwork"
  | "back"
  | "close"
  | "volume"
  | "chevron"
  | "location"
  | "info"
  | "shield"
  | "traffic";

function Icon({ name, size = 24, stroke = 2 }: { name: IconName; size?: number; stroke?: number }) {
  const paths: Record<IconName, ReactNode> = {
    map: (
      <>
        <path d="m3 6 5-3 8 3 5-3v15l-5 3-8-3-5 3Z" />
        <path d="M8 3v15M16 6v15" />
      </>
    ),
    near: (
      <>
        <circle cx="12" cy="12" r="3" />
        <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
        <circle cx="12" cy="12" r="7" />
      </>
    ),
    settings: (
      <>
        <circle cx="12" cy="12" r="3" />
        <path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.83 2.83-.06-.06A1.7 1.7 0 0 0 15 19.4a1.7 1.7 0 0 0-1 .6 1.7 1.7 0 0 0-.4 1.1V21h-4v-.09A1.7 1.7 0 0 0 8.6 19.4a1.7 1.7 0 0 0-1.88.34l-.06.06-2.83-2.83.06-.06A1.7 1.7 0 0 0 4.6 15a1.7 1.7 0 0 0-1.6-1H3v-4h.09A1.7 1.7 0 0 0 4.6 9a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.83-2.83.06.06A1.7 1.7 0 0 0 9 4.6a1.7 1.7 0 0 0 1-1.6V3h4v.09A1.7 1.7 0 0 0 15 4.6a1.7 1.7 0 0 0 1.88-.34l.06-.06 2.83 2.83-.06.06A1.7 1.7 0 0 0 19.4 9a1.7 1.7 0 0 0 1.6 1h.09v4H21a1.7 1.7 0 0 0-1.6 1Z" />
      </>
    ),
    search: (
      <>
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-4-4" />
      </>
    ),
    filter: (
      <>
        <path d="M4 6h16M7 12h10M10 18h4" />
      </>
    ),
    target: (
      <>
        <circle cx="12" cy="12" r="7" />
        <circle cx="12" cy="12" r="2" />
        <path d="M12 2v3M12 19v3M2 12h3M19 12h3" />
      </>
    ),
    layers: (
      <>
        <path d="m12 2 9 5-9 5-9-5 9-5Z" />
        <path d="m3 12 9 5 9-5M3 17l9 5 9-5" />
      </>
    ),
    refresh: (
      <>
        <path d="M20 7v5h-5" />
        <path d="M19 12a7 7 0 1 0-2 5" />
      </>
    ),
    alert: (
      <>
        <path d="M12 3 2.8 19h18.4L12 3Z" />
        <path d="M12 9v4M12 16.5v.1" />
      </>
    ),
    car: (
      <>
        <path d="m5 11 1.8-5h10.4l1.8 5" />
        <path d="M4 11h16v7H4zM7 18v2M17 18v2M7 14h.1M17 14h.1" />
      </>
    ),
    roadwork: (
      <>
        <path d="m12 3 9 9-9 9-9-9 9-9Z" />
        <path d="M9 16l3-8 3 8M10 13h4" />
      </>
    ),
    back: (
      <>
        <path d="m15 18-6-6 6-6" />
      </>
    ),
    close: (
      <>
        <path d="m6 6 12 12M18 6 6 18" />
      </>
    ),
    volume: (
      <>
        <path d="M5 10v4h4l5 4V6L9 10H5Z" />
        <path d="M17 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12" />
      </>
    ),
    chevron: (
      <>
        <path d="m9 18 6-6-6-6" />
      </>
    ),
    location: (
      <>
        <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" />
        <circle cx="12" cy="10" r="2.5" />
      </>
    ),
    info: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 11v6M12 7.5v.1" />
      </>
    ),
    shield: (
      <>
        <path d="M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3Z" />
        <path d="m9 12 2 2 4-5" />
      </>
    ),
    traffic: (
      <>
        <rect x="7" y="2" width="10" height="20" rx="3" />
        <circle cx="12" cy="7" r="1.5" />
        <circle cx="12" cy="12" r="1.5" />
        <circle cx="12" cy="17" r="1.5" />
      </>
    ),
  };
  return (
    <svg
      aria-hidden="true"
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={stroke}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {paths[name]}
    </svg>
  );
}

const risk = {
  low: "#0E359D",
  medium: "#FFD60A",
  high: "#FF9A1F",
  critical: "#E5322D",
};

function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`logo ${compact ? "logo-compact" : ""}`}>
      <span className="radar-logo">
        <i />
        <b />
      </span>
      {!compact && <strong>RiskRadar</strong>}
    </div>
  );
}

function MapCanvas({
  selected = null,
  driving = false,
  onHotspot,
}: {
  selected?: number | null;
  driving?: boolean;
  onHotspot?: (index: number) => void;
}) {
  const hotspots = [
    ["low", "52.6%", "17%"],
    ["medium", "52.2%", "20.5%"],
    ["low", "51.8%", "24%"],
    ["medium", "51.6%", "28%"],
    ["high", "51.3%", "32%"],
    ["high", "51%", "35%"],
    ["critical", "50.8%", "38%"],
    ["critical", "50.5%", "41%"],
    ["high", "50.2%", "44%"],
    ["critical", "50%", "47%"],
    ["critical", "49.8%", "50%"],
    ["critical", "49.6%", "53%"],
    ["high", "49.4%", "56%"],
    ["high", "49.2%", "59%"],
    ["medium", "49.1%", "63%"],
    ["critical", "49%", "67%"],
    ["high", "48.9%", "70%"],
    ["medium", "48.8%", "74%"],
    ["low", "48.7%", "79%"],
  ];

  return (
    <div className={`map-canvas ${driving ? "map-driving" : ""}`}>
      <svg
        className="map-art"
        viewBox="0 0 390 844"
        preserveAspectRatio="xMidYMid slice"
        aria-label="Mapa do corredor da BR-101 ao norte do Recife"
      >
        <rect width="390" height="844" fill="#F3F1E9" />
        <path
          d="M337-10c-8 86 18 141 4 221-15 84 20 151 5 240-12 75 13 144 2 223-8 58 2 117 13 180h50V-10Z"
          fill="#CFE8F4"
        />
        <path d="M0 0h112l12 107-33 80-91 29Z" fill="#E7ECFA" />
        <path d="M0 572c42-21 77-14 108 8 34 24 45 75 25 118-18 39-62 73-133 74Z" fill="#DDE6F9" />
        <path d="M238 50c31-17 64-17 91 1l4 83c-29 22-63 22-91 2Z" fill="#E9EEFB" />
        <g fill="#D3DDF4" opacity=".75">
          <path d="m28 258 75-24 32 54-49 50-70-19Z" />
          <path d="m255 598 71-20 19 57-35 45-68-18Z" />
        </g>
        <g fill="none" strokeLinecap="round" strokeLinejoin="round">
          <g stroke="#D7D3C8" strokeWidth="8">
            <path d="M28 92c61 7 105 18 171 12 54-5 93 12 139 28" />
            <path d="M10 207c59-7 101 15 155 12 61-3 98-21 170-14" />
            <path d="M16 337c58-11 95 13 145 7 67-8 102-34 178-20" />
            <path d="M8 457c62 16 104-1 154 7 61 10 107 35 177 17" />
            <path d="M17 594c54-9 93 19 144 15 63-5 111-31 176-21" />
            <path d="M4 731c69 6 107-17 159-10 63 8 113 30 177 13" />
          </g>
          <g stroke="#FFFFFF" strokeWidth="5">
            <path d="M28 92c61 7 105 18 171 12 54-5 93 12 139 28" />
            <path d="M10 207c59-7 101 15 155 12 61-3 98-21 170-14" />
            <path d="M16 337c58-11 95 13 145 7 67-8 102-34 178-20" />
            <path d="M8 457c62 16 104-1 154 7 61 10 107 35 177 17" />
            <path d="M17 594c54-9 93 19 144 15 63-5 111-31 176-21" />
            <path d="M4 731c69 6 107-17 159-10 63 8 113 30 177 13" />
            <path d="M81 8c-4 68 14 104 5 161-9 59 17 106 6 164-12 63 9 111-1 177" />
            <path d="M287 3c8 67-12 118-2 174 11 59-8 112 5 169 12 54-5 113 3 170" />
            <path d="M124 392c-9 72 13 124 1 187-10 54 11 105 3 166" />
            <path d="M260 394c8 54-9 96 2 148 10 48-6 89 3 141" />
          </g>
          <g stroke="#E6E2D8" strokeWidth="2.5">
            <path d="M32 148c43 12 80 4 121 17M247 157c31-7 53 0 81 13" />
            <path d="M33 282c43-13 73-4 115 8M246 266c31 13 58 10 85 2" />
            <path d="M39 401c40 8 76 1 111 11M244 405c37-10 58-4 86 7" />
            <path d="M33 532c41-12 76-4 118 5M241 526c38 9 62 4 91-5" />
            <path d="M42 665c39 12 69 5 105 12M243 660c36-11 62-5 86 4" />
          </g>
          <path
            d="M207-20c3 84-2 146-3 221-1 70-5 140-7 209-2 78-4 149-5 225-1 72-2 146-2 229"
            stroke="#D77235"
            strokeWidth="13"
          />
          <path
            d="M207-20c3 84-2 146-3 221-1 70-5 140-7 209-2 78-4 149-5 225-1 72-2 146-2 229"
            stroke="#F6A84C"
            strokeWidth="8"
          />
          <path d="M18 248c70 3 126-8 186-12 50-4 91-1 137 14" stroke="#D75E45" strokeWidth="9" />
          <path d="M18 248c70 3 126-8 186-12 50-4 91-1 137 14" stroke="#F29563" strokeWidth="5" />
          <path d="M21 515c65-7 116-6 173 3 58 9 96 9 143-2" stroke="#E0A044" strokeWidth="8" />
          <path d="M21 515c65-7 116-6 173 3 58 9 96 9 143-2" stroke="#F6C16A" strokeWidth="4" />
        </g>
        <g fill="#61706B" fontFamily="Inter, sans-serif">
          <text x="238" y="84" fontSize="13" fontWeight="700">
            Igarassu
          </text>
          <text x="32" y="184" fontSize="9" fontWeight="600">
            Cruz de Rebouças
          </text>
          <text x="227" y="296" fontSize="13" fontWeight="700">
            Paulista
          </text>
          <text x="33" y="382" fontSize="9" fontWeight="600">
            Jardim Paulista
          </text>
          <text x="242" y="439" fontSize="9" fontWeight="600">
            Rio Doce
          </text>
          <text x="239" y="566" fontSize="13" fontWeight="700">
            Olinda
          </text>
          <text x="35" y="638" fontSize="9" fontWeight="600">
            Dois Unidos
          </text>
          <text x="229" y="742" fontSize="14" fontWeight="700">
            Recife
          </text>
          <text x="35" y="794" fontSize="9" fontWeight="600">
            Casa Amarela
          </text>
          <text x="261" y="112" fontSize="8" fill="#0E359D">
            Mata do Engenho
          </text>
          <text x="22" y="701" fontSize="8" fill="#0E359D">
            Reserva de Dois Irmãos
          </text>
        </g>
        <g fill="#071A4D" fontFamily="Inter, sans-serif" fontWeight="800" fontSize="8">
          <rect x="177" y="187" width="52" height="18" rx="6" fill="#fff" stroke="#D77235" />
          <text x="185" y="199">
            BR-101
          </text>
          <rect x="272" y="226" width="50" height="18" rx="6" fill="#fff" stroke="#D75E45" />
          <text x="280" y="238">
            PE-048
          </text>
          <rect x="278" y="499" width="50" height="18" rx="6" fill="#fff" stroke="#E0A044" />
          <text x="286" y="511">
            PE-015
          </text>
        </g>
      </svg>
      {!driving && (
        <>
          {hotspots.map(([level, left, top], index) => (
            <button
              aria-label={`Trecho de risco ${level} na BR-101`}
              className={`hotspot ${level} ${selected === index ? "selected" : ""}`}
              key={`${level}-${top}`}
              style={{ left, top }}
              onClick={() => onHotspot?.(index)}
            />
          ))}
          <span className="incident-road-segment accident" style={{ left: "49.6%", top: "45%" }} />
          <span className="incident-road-dot traffic" style={{ left: "49.2%", top: "61%" }} />
          <span className="incident-road-dot stopped" style={{ left: "48.8%", top: "76.5%" }} />
          <span className="incident-pin roadwork compact" style={{ left: "51%", top: "29%" }}>
            <Icon name="roadwork" size={13} />
          </span>
        </>
      )}
      <div className={`user-marker ${driving ? "driving-user" : ""}`}>
        <i />
      </div>
    </div>
  );
}

function BottomNav({ tab, setTab }: { tab: string; setTab: (tab: string) => void }) {
  const items: { id: string; label: string; icon: IconName }[] = [
    { id: "map", label: "Mapa", icon: "map" },
    { id: "near", label: "Perto de mim", icon: "near" },
    { id: "settings", label: "Configurações", icon: "settings" },
  ];
  return (
    <nav className="bottom-nav" aria-label="Navegação principal">
      {items.map((item) => (
        <button
          key={item.id}
          className={tab === item.id ? "active" : ""}
          onClick={() => setTab(item.id)}
        >
          <span>
            <Icon name={item.icon} size={22} />
          </span>
          <small>{item.label}</small>
        </button>
      ))}
    </nav>
  );
}

function Onboarding({ finish }: { finish: () => void }) {
  const [slide, setSlide] = useState(0);
  const slides = [
    {
      eyebrow: "Rotas mais seguras",
      title: "Veja os trechos de maior risco do Nordeste",
      text: "Identifique hotspots nas rodovias federais antes de sair.",
    },
    {
      eyebrow: "Aviso no momento certo",
      title: "Receba alertas antes do trecho perigoso",
      text: "Alertas claros e por voz para manter seus olhos na estrada.",
    },
    {
      eyebrow: "Pronto para a estrada",
      title: "Funciona offline com dados da PRF",
      text: "Permita sua localização para avisos durante o trajeto.",
    },
  ];
  return (
    <main className="onboarding">
      <div className="onboard-top">
        <Logo />
        <button onClick={finish}>Pular</button>
      </div>
      <div className="onboard-visual" aria-hidden="true">
        <div className="radar-rings">
          <i />
          <i />
          <i />
          <span>
            <Icon name={slide === 2 ? "location" : "shield"} size={38} />
          </span>
        </div>
        <div className="mini-road">
          <span />
          <span />
          <b />
        </div>
      </div>
      <section className="onboard-copy">
        <p>{slides[slide].eyebrow}</p>
        <h1>{slides[slide].title}</h1>
        <span>{slides[slide].text}</span>
        {slide === 2 && (
          <div className="safety-note">
            <Icon name="alert" size={18} /> Não use o celular enquanto dirige.
          </div>
        )}
      </section>
      <div className="onboard-bottom">
        <div className="dots">
          {slides.map((_, i) => (
            <i key={i} className={slide === i ? "active" : ""} />
          ))}
        </div>
        <button
          className="primary-lime"
          onClick={() => (slide < 2 ? setSlide(slide + 1) : finish())}
        >
          {slide === 2 ? "Permitir localização" : slide === 0 ? "Começar" : "Continuar"}{" "}
          <Icon name="chevron" size={20} />
        </button>
      </div>
    </main>
  );
}

function MapTopLayer({ toggleOffline }: { toggleOffline: () => void }) {
  const incidentLegend = [
    ["#E5322D", "Acidente"],
    ["#FF9A1F", "Interdição"],
    ["#8A94A6", "Veículo parado"],
    ["#FFD60A", "Congestionamento"],
    ["#A89B94", "Obras"],
  ];
  return (
    <div className="map-top">
      <div className="map-summary-card">
        <div>
          <strong>75 trechos no mapa</strong>
          <span>Todas as UFs · Todas as BRs · nível baixo+</span>
        </div>
        <button>
          <Icon name="filter" size={17} /> Filtros
        </button>
      </div>
      <div className="map-info-row">
        <div className="map-legend-card">
          <div className="legend-group risk-legend">
            <span>
              <i style={{ background: risk.low }} />
              Baixo
            </span>
            <span>
              <i style={{ background: risk.medium }} />
              Médio
            </span>
            <span>
              <i style={{ background: risk.high }} />
              Alto
            </span>
            <span>
              <i style={{ background: risk.critical }} />
              Crítico
            </span>
          </div>
          <div className="legend-divider" />
          <div className="legend-group incident-legend">
            {incidentLegend.map(([color, label]) => (
              <span key={label}>
                <i style={{ background: color }} />
                {label}
              </span>
            ))}
          </div>
        </div>
        <div className="map-status-stack">
          <button className="incident-status" onClick={toggleOffline}>
            <i />
            <span>
              <strong>59 acidentes</strong>
              <small>há 3 min</small>
            </span>
            <Icon name="refresh" size={17} />
          </button>
          <button className="recenter-button" aria-label="Recentralizar mapa">
            <Icon name="target" size={22} />
          </button>
        </div>
      </div>
    </div>
  );
}

function MapHome({ setPage }: { setPage: (page: string) => void }) {
  const [selected, setSelected] = useState<number | null>(null);
  const [offline, setOffline] = useState(false);
  return (
    <div className="map-screen">
      <MapCanvas selected={selected} onHotspot={setSelected} />
      <MapTopLayer toggleOffline={() => setOffline(!offline)} />
      {offline && (
        <div className="offline-banner">
          <Icon name="info" size={17} /> Você está offline · hotspots disponíveis
        </div>
      )}
      {selected !== null && (
        <SelectedSheet close={() => setSelected(null)} details={() => setPage("details")} />
      )}
    </div>
  );
}

function SelectedSheet({ close, details }: { close: () => void; details: () => void }) {
  return (
    <section className="bottom-sheet">
      <button aria-label="Fechar detalhes" className="sheet-close" onClick={close}>
        <Icon name="close" size={18} />
      </button>
      <div className="drag-handle" />
      <div className="sheet-title">
        <div>
          <span className="risk-pill critical">CRÍTICO</span>
          <h2>BR-101 · km 70</h2>
          <p>Recife/PE</p>
        </div>
        <div className="score">
          <strong>92</strong>
          <small>/100</small>
        </div>
      </div>
      <p className="accident-total">
        <strong>184 acidentes</strong> em 5 anos
      </p>
      <div className="mini-stats">
        <span>
          <strong>247</strong> vítimas
        </span>
        <span>
          <strong>219</strong> feridos
        </span>
        <span>
          <strong>28</strong> mortos
        </span>
      </div>
      <div className="sheet-buttons">
        <button className="primary-blue" onClick={details}>
          Ver detalhes
        </button>
        <button className="secondary">Abrir no app de mapas</button>
      </div>
    </section>
  );
}

function Details({ back }: { back: () => void }) {
  return (
    <main className="detail-page">
      <header className="detail-header">
        <button aria-label="Voltar" onClick={back}>
          <Icon name="back" />
        </button>
        <div>
          <span>BR-101 · km 70</span>
          <h1>Recife/PE</h1>
          <b className="risk-pill critical">CRÍTICO</b>
        </div>
        <div className="header-score">
          <strong>92</strong>
          <small>/100</small>
        </div>
      </header>
      <div className="detail-content">
        <section className="data-card">
          <div className="card-heading">
            <h2>Resumo de vítimas</h2>
            <small>últimos 5 anos</small>
          </div>
          <div className="big-stats">
            <div>
              <strong>247</strong>
              <span>vítimas</span>
            </div>
            <div>
              <strong>219</strong>
              <span>feridos</span>
            </div>
            <div>
              <strong>28</strong>
              <span>mortos</span>
            </div>
          </div>
        </section>
        <section className="data-card">
          <h2>Principais causas</h2>
          {[
            ["Reação tardia", 82],
            ["Velocidade incompatível", 64],
            ["Acesso irregular", 43],
          ].map(([label, value]) => (
            <div className="bar-row" key={label}>
              <span>{label}</span>
              <b>{value}%</b>
              <i>
                <em style={{ width: `${value}%` }} />
              </i>
            </div>
          ))}
        </section>
        <section className="data-card">
          <h2>Tipos de acidente</h2>
          <div className="type-grid">
            <span>
              <Icon name="car" />
              Colisão traseira <b>42%</b>
            </span>
            <span>
              <Icon name="traffic" />
              Colisão lateral <b>31%</b>
            </span>
            <span>
              <Icon name="alert" />
              Atropelamento <b>18%</b>
            </span>
            <span>
              <Icon name="roadwork" />
              Outros <b>9%</b>
            </span>
          </div>
        </section>
        <section className="data-card">
          <h2>Fase do dia</h2>
          <div className="day-chart">
            {[
              ["Amanhecer", 32],
              ["Pleno dia", 68],
              ["Anoitecer", 45],
              ["Plena noite", 86],
            ].map(([label, value]) => (
              <div key={label}>
                <b style={{ height: `${value}%` }} />
                <span>{label}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="data-card">
          <div className="card-heading">
            <h2>Acidentes por ano</h2>
            <small>2026 parcial</small>
          </div>
          <div className="year-chart">
            {[
              ["2022", 28],
              ["2023", 36],
              ["2024", 42],
              ["2025", 49],
              ["2026", 21],
            ].map(([year, value]) => (
              <div key={year}>
                <i style={{ height: `${Number(value) * 1.5}px` }} />
                <b>{value}</b>
                <span>{year}</span>
              </div>
            ))}
          </div>
        </section>
        <section className="data-card">
          <h2>Infraestrutura próxima</h2>
          <div className="infra-chips">
            <span>2 semáforos</span>
            <span>3 faixas</span>
            <span>1 redutor</span>
            <span>2 câmeras</span>
          </div>
        </section>
        <p className="disclaimer">
          <Icon name="info" size={17} /> Dados históricos, não substituem a atenção ao dirigir.
        </p>
      </div>
      <div className="sticky-action">
        <button className="primary-blue" onClick={back}>
          <Icon name="map" size={20} /> Mostrar no mapa
        </button>
      </div>
    </main>
  );
}

function NearMe() {
  const [segment, setSegment] = useState<"risk" | "live">("risk");
  const [permission, setPermission] = useState(true);
  const [empty, setEmpty] = useState(false);
  return (
    <main className="list-page">
      <header className="near-header">
        <Logo compact />
        <div>
          <span>Perto de mim</span>
          <h1>Ao redor da sua rota</h1>
          <p>
            <i /> Localização ativa · Recife
          </p>
        </div>
      </header>
      <div className="list-content">
        <div className="segment-control">
          <button className={segment === "risk" ? "active" : ""} onClick={() => setSegment("risk")}>
            Trechos de risco
          </button>
          <button className={segment === "live" ? "active" : ""} onClick={() => setSegment("live")}>
            Acidentes agora
          </button>
        </div>
        {!permission ? (
          <div className="empty-state">
            <span>
              <Icon name="location" size={34} />
            </span>
            <h2>Ative sua localização</h2>
            <p>Precisamos dela para ordenar os riscos mais próximos.</p>
            <button className="primary-blue" onClick={() => setPermission(true)}>
              Permitir localização
            </button>
          </div>
        ) : empty ? (
          <div className="empty-state">
            <span>
              <Icon name="near" size={34} />
            </span>
            <h2>Nada por perto agora</h2>
            <p>
              Não encontramos {segment === "risk" ? "trechos de risco" : "acidentes"} no raio
              selecionado.
            </p>
            <button className="primary-blue" onClick={() => setEmpty(false)}>
              Aumentar área de busca
            </button>
          </div>
        ) : segment === "risk" ? (
          <>
            <div className="section-label">
              <span>Mais próximos</span>
              <small>por distância</small>
            </div>
            {[
              ["1,2 km", "BR-101 · Recife", "CRÍTICO", "92"],
              ["3,8 km", "BR-232 · Jaboatão", "ALTO", "78"],
              ["6,4 km", "BR-101 · Paulista", "MÉDIO", "61"],
            ].map((item, i) => (
              <article className="near-card" key={item[0]}>
                <strong className="distance">{item[0]}</strong>
                <div>
                  <h2>
                    <i
                      className={`risk-dot ${i === 0 ? "critical" : i === 1 ? "high" : "medium"}`}
                    />
                    {item[1]}
                  </h2>
                  <p>Trecho de 2,4 km · sentido Sul</p>
                  <span
                    className={`risk-pill ${i === 0 ? "critical" : i === 1 ? "high" : "medium"}`}
                  >
                    {item[2]}
                  </span>
                </div>
                <b className="small-score">{item[3]}</b>
              </article>
            ))}
          </>
        ) : (
          <>
            <div className="zoom-message">Aproxime para ver acidentes</div>
            <div className="region-message">
              <Icon name="info" size={16} /> Acidentes só no Nordeste
            </div>
            {[
              ["car", "Colisão entre dois veículos", "2,1 km", "reportado há 8 min"],
              ["roadwork", "Faixa interditada para obras", "4,6 km", "reportado há 14 min"],
              ["traffic", "Trânsito intenso", "7,3 km", "reportado há 19 min"],
            ].map((item) => (
              <article
                className={`incident-card ${
                  item[0] === "car" ? "accident" : item[0] === "roadwork" ? "roadwork" : "traffic"
                }`}
                key={item[1]}
              >
                <span>
                  <Icon name={item[0] as IconName} />
                </span>
                <div>
                  <h2>{item[1]}</h2>
                  <p>BR-101 · {item[2]}</p>
                  <small>{item[3]}</small>
                </div>
                <Icon name="chevron" size={18} />
              </article>
            ))}
            <p className="attribution">Incidentes: © TomTom</p>
          </>
        )}
        <div className="state-actions">
          <button className="text-action" onClick={() => setPermission(false)}>
            Estado sem permissão
          </button>
          <button className="text-action" onClick={() => setEmpty(true)}>
            Estado vazio
          </button>
        </div>
      </div>
    </main>
  );
}

function Toggle({ on = true }: { on?: boolean }) {
  const [active, setActive] = useState(on);
  return (
    <button
      aria-label={active ? "Desativar" : "Ativar"}
      className={`toggle ${active ? "on" : ""}`}
      onClick={() => setActive(!active)}
    >
      <i />
    </button>
  );
}

function Settings({ about, driving }: { about: () => void; driving: () => void }) {
  return (
    <main className="settings-page">
      <header className="page-header">
        <Logo compact />
        <div>
          <span>Preferências</span>
          <h1>Configurações</h1>
        </div>
      </header>
      <div className="settings-content">
        <h2>Alertas</h2>
        <section className="settings-card">
          <div className="setting-row">
            <div>
              <strong>Alertas de proximidade</strong>
              <small>Avisar antes do trecho</small>
            </div>
            <Toggle />
          </div>
          <div className="setting-block">
            <strong>Raio do alerta</strong>
            <div className="tiny-segment">
              <button>500 m</button>
              <button className="active">1 km</button>
              <button>2 km</button>
            </div>
          </div>
          <div className="setting-row">
            <div>
              <strong>Nível mínimo</strong>
              <small>Alto ou crítico</small>
            </div>
            <button className="row-value">
              Alto <Icon name="chevron" size={17} />
            </button>
          </div>
          <div className="setting-row">
            <div>
              <strong>Alertas por voz</strong>
              <small>Português (Brasil)</small>
            </div>
            <Toggle />
          </div>
        </section>
        <h2>Acidentes em tempo real</h2>
        <section className="settings-card">
          {["Acidentes", "Interdições", "Veículos parados", "Obras e trânsito"].map((label, i) => (
            <div className="setting-row compact" key={label}>
              <strong>{label}</strong>
              <Toggle on={i !== 2} />
            </div>
          ))}
          <div className="setting-block">
            <strong>Intervalo de atualização</strong>
            <div className="tiny-segment four">
              <button>5</button>
              <button className="active">10</button>
              <button>15</button>
              <button>20 min</button>
            </div>
          </div>
          <div className="quota">
            <div>
              <strong>Cota mensal</strong>
              <small>642 de 1.000 consultas</small>
            </div>
            <i>
              <em />
            </i>
          </div>
        </section>
        <h2>Dados</h2>
        <section className="settings-card">
          <div className="setting-row">
            <div>
              <strong>Base de hotspots</strong>
              <small>PRF · versão 2026.03</small>
            </div>
            <button className="row-value">Atualizar agora</button>
          </div>
          <div className="setting-row">
            <div>
              <strong>Armazenamento offline</strong>
              <small>38,4 MB</small>
            </div>
            <button className="row-value">Limpar cache</button>
          </div>
        </section>
        <button className="settings-link" onClick={driving}>
          <Icon name="alert" size={20} /> Ver alerta de condução <Icon name="chevron" size={18} />
        </button>
        <button className="settings-link" onClick={about}>
          <Icon name="info" size={20} /> Sobre e metodologia <Icon name="chevron" size={18} />
        </button>
        <button className="restore">Restaurar padrões</button>
        <small className="version">RiskRadar 1.0.0</small>
      </div>
    </main>
  );
}

function About({ back }: { back: () => void }) {
  return (
    <main className="about-page">
      <header className="simple-header">
        <button onClick={back}>
          <Icon name="back" />
        </button>
        <h1>Sobre o RiskRadar</h1>
      </header>
      <div className="about-content">
        <Logo />
        <p className="lead">
          Informação simples para decisões mais seguras nas rodovias do Nordeste.
        </p>
        <section>
          <h2>De onde vêm os dados</h2>
          <p>
            Os hotspots usam dados abertos de acidentes da Polícia Rodoviária Federal (PRF),
            consolidados por trecho de rodovia.
          </p>
        </section>
        <section>
          <h2>Como o risco é calculado</h2>
          <p>
            Combinamos a frequência de acidentes, gravidade, número de vítimas e recorrência
            recente. O resultado é uma pontuação de 0 a 100, agrupada em quatro níveis.
          </p>
        </section>
        <section>
          <h2>Limitações</h2>
          <p>
            Condições da via mudam. Dados históricos indicam padrões, mas não preveem um acidente.
            Incidentes ao vivo dependem de cobertura e conexão.
          </p>
        </section>
        <div className="safety-card">
          <Icon name="shield" />
          <div>
            <strong>Segurança em primeiro lugar</strong>
            <p>Planeje antes de sair. Não interaja com o aplicativo enquanto estiver dirigindo.</p>
          </div>
        </div>
        <section>
          <h2>Atribuições</h2>
          <p>
            Mapa © OpenStreetMap contributors
            <br />
            Incidentes em tempo real © TomTom
            <br />
            Dados históricos © PRF
          </p>
        </section>
        <small>Feito para motoristas do Nordeste brasileiro.</small>
      </div>
    </main>
  );
}

function DrivingAlert({ close }: { close: () => void }) {
  const [incident, setIncident] = useState(false);
  const [muted, setMuted] = useState(false);
  return (
    <main className="driving-screen">
      <MapCanvas driving />
      <section className={`driving-banner ${incident ? "incident" : ""}`}>
        <span className="warning-icon">
          <Icon name={incident ? "car" : "alert"} size={26} />
        </span>
        <div>
          <strong>
            {incident ? "Acidente à frente · 1,5 km" : "Trecho de risco ALTO em 800 m"}
          </strong>
          <p>
            {incident
              ? "Reduza a velocidade com segurança"
              : "BR-232 · km 18 · Cabo de Santo Agostinho"}
          </p>
        </div>
        <button aria-label="Dispensar alerta" onClick={close}>
          <Icon name="close" size={21} />
        </button>
      </section>
      <button className={`voice-button ${muted ? "muted" : ""}`} onClick={() => setMuted(!muted)}>
        <Icon name="volume" />
        <span>{muted ? "Voz desligada" : "Aviso por voz"}</span>
      </button>
      <button className="alert-variant" onClick={() => setIncident(!incident)}>
        {incident ? "Ver alerta de trecho" : "Ver alerta de acidente"}
      </button>
    </main>
  );
}

export default function App() {
  const [onboarded, setOnboarded] = useState(false);
  const [tab, setTab] = useState("map");
  const [page, setPage] = useState("main");

  if (!onboarded) return <Onboarding finish={() => setOnboarded(true)} />;
  if (page === "details") return <Details back={() => setPage("main")} />;
  if (page === "about") return <About back={() => setPage("main")} />;
  if (page === "driving") return <DrivingAlert close={() => setPage("main")} />;

  return (
    <div className="app-shell">
      {tab === "map" && <MapHome setPage={setPage} />}
      {tab === "near" && <NearMe />}
      {tab === "settings" && (
        <Settings about={() => setPage("about")} driving={() => setPage("driving")} />
      )}
      <BottomNav tab={tab} setTab={setTab} />
    </div>
  );
}
