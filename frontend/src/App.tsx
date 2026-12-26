import { useEffect, useState, type FormEvent } from "react";
import { Activity, BarChart3, Bell, Calculator, LayoutDashboard, LineChart, LogOut, Settings, ShieldCheck, TrendingUp } from "lucide-react";

type Dashboard = {
  data_mode: string;
  market_data: string;
  indices: Record<string, { last: number; change_pct: number }>;
  market_regime: string;
  advance_decline: { advances: number; declines: number; ratio: number | null };
  stocks_analysed: number;
  qualified_signals: number;
  top_intraday: any[];
  top_swing: any[];
  warning?: string | null;
};

type BeforeInstallPromptEvent = Event & {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed"; platform: string }>;
};

const nav = [
  ["Dashboard", LayoutDashboard], ["Intraday", Activity], ["Swing", TrendingUp],
  ["All Stocks", BarChart3], ["Backtesting", LineChart], ["Risk Calculator", Calculator],
  ["Settings", Settings],
] as const;

async function getJson<T>(path: string): Promise<T> {
  const token = localStorage.getItem("marketmind_access_token");
  const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || ""}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (response.status === 401) throw new Error("Access token rejected. Sign in again.");
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

export default function App() {
  const [active, setActive] = useState("Dashboard");
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [signals, setSignals] = useState<any[]>([]);
  const [risk, setRisk] = useState({ capital: 100000, entry: 100, exit_price: 102, stop_loss: 98, quantity: 50, direction: "BUY" });
  const [riskResult, setRiskResult] = useState<any>(null);
  const [loadError, setLoadError] = useState("");
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [isStandalone, setIsStandalone] = useState(() => window.matchMedia("(display-mode: standalone)").matches);
  const [showWelcome, setShowWelcome] = useState(() => !window.matchMedia("(display-mode: standalone)").matches);
  const [showInstallGuide, setShowInstallGuide] = useState(false);
  const [accessToken, setAccessToken] = useState(() => localStorage.getItem("marketmind_access_token") || "");
  const [tokenDraft, setTokenDraft] = useState("");

  useEffect(() => {
    const handler = (event: Event) => {
      event.preventDefault();
      setInstallPrompt(event as BeforeInstallPromptEvent);
    };
    const installedHandler = () => {
      setIsStandalone(true);
      setInstallPrompt(null);
      setShowWelcome(false);
      setShowInstallGuide(false);
    };
    window.addEventListener("beforeinstallprompt", handler);
    window.addEventListener("appinstalled", installedHandler);
    return () => {
      window.removeEventListener("beforeinstallprompt", handler);
      window.removeEventListener("appinstalled", installedHandler);
    };
  }, []);

  useEffect(() => {
    if (!accessToken) return;
    getJson<Dashboard>("/api/dashboard")
      .then(data => { setDashboard(data); setLoadError(""); })
      .catch(error => { setDashboard(null); setLoadError(error instanceof Error ? error.message : "Unable to reach MarketMind API."); });
  }, [accessToken]);

  useEffect(() => {
    if (!accessToken) return;
    if (active === "Intraday" || active === "Swing") {
      getJson<any>(active === "Intraday" ? "/api/scanner/intraday" : "/api/scanner/swing")
        .then(data => { setSignals(data.opportunities || []); setLoadError(data.message || ""); })
        .catch(() => { setSignals([]); setLoadError("Scanner API is unavailable."); });
    }
  }, [active, accessToken]);

  async function calculateRisk() {
    const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || ""}/api/risk/calculate`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("marketmind_access_token") || ""}` },
      body: JSON.stringify(risk),
    });
    if (!response.ok) throw new Error(`Risk calculation failed (${response.status})`);
    setRiskResult(await response.json());
  }

  function saveAccessToken(event: FormEvent) {
    event.preventDefault();
    const value = tokenDraft.trim();
    if (!value) return;
    localStorage.setItem("marketmind_access_token", value);
    setAccessToken(value);
    setTokenDraft("");
  }

  function lockApp() {
    localStorage.removeItem("marketmind_access_token");
    setAccessToken("");
    setDashboard(null);
    setSignals([]);
  }

  async function installApp() {
    if (!installPrompt) {
      setShowWelcome(false);
      setShowInstallGuide(true);
      return;
    }
    await installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    setInstallPrompt(null);
    if (choice.outcome === "accepted") setShowWelcome(false);
  }

  const installDialogs = <>
    {showWelcome && !isStandalone && (
      <div className="modal-backdrop">
        <section className="install-dialog" role="dialog" aria-modal="true" aria-labelledby="welcome-title">
          <div className="brand login-brand"><ShieldCheck size={23}/><span>MarketMind <b>AI</b></span></div>
          <p className="eyebrow">WELCOME · INDIAN STOCK MARKET RESEARCH</p>
          <h2 id="welcome-title">MarketMind works in your browser</h2>
          <p className="dialog-copy">No download or installation is required. Continue in your browser, or optionally add MarketMind to your home screen for quicker access. This app supports independent Indian stock-market research—not decisions on your behalf.</p>
          <div className="disclaimer">
            <strong>Important disclaimer</strong>
            <p>For research and educational use only. It is not financial advice, does not guarantee returns, and does not place trades. Markets involve risk; verify information and make your own decisions.</p>
          </div>
          <div className="dialog-actions">
            <button className="primary" onClick={() => setShowWelcome(false)}>Continue in browser</button>
            <button className="secondary-button" onClick={installApp}>Install app (optional)</button>
          </div>
        </section>
      </div>
    )}
    {showInstallGuide && (
      <div className="modal-backdrop">
        <section className="install-dialog" role="dialog" aria-modal="true" aria-labelledby="install-guide-title">
          <button className="dialog-close" aria-label="Close install instructions" onClick={() => setShowInstallGuide(false)}>×</button>
          <p className="eyebrow">INSTALL MARKETMIND</p>
          <h2 id="install-guide-title">Add the app to your home screen</h2>
          <p className="dialog-copy">In Android Chrome, open the browser menu <strong>⋮</strong>, then choose <strong>Install app</strong> or <strong>Add to Home screen</strong>. The installed app opens full-screen.</p>
          <p className="dialog-copy">This research tool does not place orders. Market analysis is not a promise of performance or a substitute for your own judgment.</p>
          <button className="primary" onClick={() => setShowInstallGuide(false)}>Got it</button>
        </section>
      </div>
    )}
  </>;

  const indices = dashboard?.indices || {};
  if (!accessToken) {
    return (
      <div className="login-screen">
        <form className="login-card" onSubmit={saveAccessToken}>
          <div className="brand login-brand"><ShieldCheck size={23}/><span>MarketMind <b>AI</b></span></div>
          {!isStandalone && <button className="install-button login-install" type="button" onClick={installApp}>Install app</button>}
          <p className="eyebrow">PRIVATE PERSONAL ACCESS</p>
          <h1>Connect your app</h1>
          <p>Enter the access token you configured on the backend host. It is saved only in this browser on this device.</p>
          <label htmlFor="access-token">Backend access token</label>
          <input id="access-token" type="password" autoComplete="current-password" value={tokenDraft} onChange={event => setTokenDraft(event.target.value)} required />
          <button className="primary" type="submit">Unlock MarketMind</button>
        </form>
        {installDialogs}
      </div>
    );
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand"><ShieldCheck size={22}/><span>MarketMind <b>AI</b></span></div>
        <nav>{nav.map(([label, Icon]) => (
          <button key={label} title={label} aria-label={label} className={active === label ? "active" : ""} onClick={() => setActive(label)}>
            <Icon size={18}/><span>{label}</span>
          </button>
        ))}</nav>
      </aside>
      <main>
        <header>
          <div><p className="eyebrow">QUANTITATIVE RESEARCH</p><h1>{active}</h1></div>
          <div className="status"><span className={`dot ${dashboard?.data_mode === "demo" ? "demo" : dashboard ? "live" : ""}`}/>{dashboard ? `${dashboard.data_mode.toUpperCase()} MODE` : "CONNECTING"}</div>
          <button className="icon-button" aria-label="Notifications"><Bell size={19}/></button>
          {!isStandalone && <button className="install-button" onClick={installApp}>Install app</button>}
          <button className="icon-button" aria-label="Lock app" title="Lock app" onClick={lockApp}><LogOut size={18}/></button>
        </header>

        {loadError && <div className="alert" role="status">{loadError}</div>}
        {dashboard?.warning && <div className="alert">{dashboard.warning}</div>}

        {active === "Dashboard" && <>
          <section className="grid indices">
            {Object.entries(indices).map(([name, value]) => (
              <article className="card" key={name}>
                <div className="card-label">{name}</div>
                <strong>{value.last.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</strong>
                <span className={value.change_pct >= 0 ? "positive" : "negative"}>{value.change_pct >= 0 ? "+" : ""}{value.change_pct}%</span>
              </article>
            ))}
          </section>
          <section className="grid stats">
            <article className="card"><div className="card-label">Market regime</div><strong>{dashboard?.market_regime || "SIDEWAYS"}</strong></article>
            <article className="card"><div className="card-label">Stocks analysed</div><strong>{dashboard?.stocks_analysed || 0}</strong></article>
            <article className="card"><div className="card-label">Qualified signals</div><strong>{dashboard?.qualified_signals || 0}</strong></article>
            <article className="card"><div className="card-label">Data status</div><strong className="small">{dashboard?.market_data || "DEMO DATA"}</strong></article>
          </section>
          <article className="card opportunities">
            <div className="section-head"><div><p className="eyebrow">CURRENT SCAN</p><h2>High-quality opportunities</h2></div></div>
            <div className="empty"><BarChart3 size={28}/><strong>NO HIGH-QUALITY OPPORTUNITY FOUND.</strong><span>Signals appear only when evidence passes validation.</span></div>
          </article>
        </>}

        {(active === "Intraday" || active === "Swing") && (
          <section className="card table-card">
            <div className="section-head"><div><p className="eyebrow">{active.toUpperCase()} SCANNER</p><h2>Ranked opportunities</h2></div><span className="badge">{dashboard?.data_mode?.toUpperCase() || "CONNECTING"}</span></div>
            {signals.length === 0 ? <div className="empty"><strong>{loadError || "NO HIGH-QUALITY OPPORTUNITY FOUND."}</strong></div> :
              <div className="table">{signals.map((s) => (
                <article className="signal-row" key={s.symbol}>
                  <div><strong>{s.symbol}</strong><span>{s.direction} · {s.strategy}</span></div>
                  <div><span>Entry</span><strong>₹{s.entry}</strong></div>
                  <div><span>Stop</span><strong>₹{s.stop_loss}</strong></div>
                  <div><span>R/R</span><strong>{s.risk_reward}</strong></div>
                  <div><span>Score</span><strong>{s.score}</strong></div>
                </article>
              ))}</div>}
          </section>
        )}

        {active === "Risk Calculator" && (
          <section className="card calculator">
            <h2>Position & net P&amp;L calculator</h2>
            <div className="form-grid">
              {Object.entries(risk).filter(([key]) => key !== "direction").map(([key, value]) => (
                <label key={key}>{key.replace(/_/g, " ")}<input type="number" value={value as number} onChange={e => setRisk({...risk, [key]: Number(e.target.value)})}/></label>
              ))}
              <label>Direction<select value={risk.direction} onChange={e => setRisk({...risk, direction: e.target.value})}><option>BUY</option><option>SELL</option></select></label>
            </div>
            <button className="primary" onClick={calculateRisk}>Calculate estimate</button>
            {riskResult && <div className="risk-results">
              {Object.entries(riskResult).map(([key, value]) => <div key={key}><span>{key.replace(/_/g, " ")}</span><strong>{String(value)}</strong></div>)}
            </div>}
          </section>
        )}

        {["All Stocks", "Backtesting", "Settings"].includes(active) && (
          <section className="card placeholder"><h2>{active}</h2><p>{active === "Backtesting" ? "Run synthetic and historical backtests through /api/backtesting/run." : "This view is available through the REST API and can be extended."}</p></section>
        )}
      </main>
      {installDialogs}
    </div>
  );
}
