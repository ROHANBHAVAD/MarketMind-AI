import { useEffect, useRef, useState } from "react";
import { Activity, BarChart3, Bell, Calculator, LayoutDashboard, LineChart, Settings, ShieldCheck, TrendingUp } from "lucide-react";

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

type ApiHealth = {
  status: string;
  data_mode: string;
  market_data: string;
};

type MarketSignal = {
  symbol: string;
  direction: string;
  strategy: string;
  entry: number;
  stop_loss: number;
  risk_reward: number;
  score: number;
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

async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (response.status === 503) throw new Error("The backend is not configured yet. The app is open, but live data is unavailable.");
  if (response.status === 502) throw new Error("The backend is waking up or temporarily unavailable. Please retry.");
  if (!response.ok) throw new Error(`Request failed: ${response.status}`);
  return response.json();
}

export default function App() {
  const [active, setActive] = useState("Dashboard");
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [apiHealth, setApiHealth] = useState<ApiHealth | null>(null);
  const [apiHealthError, setApiHealthError] = useState("");
  const [dashboardSignals, setDashboardSignals] = useState<MarketSignal[]>([]);
  const [signals, setSignals] = useState<any[]>([]);
  const [risk, setRisk] = useState({ capital: 100000, entry: 100, exit_price: 102, stop_loss: 98, quantity: 50, direction: "BUY" });
  const [riskResult, setRiskResult] = useState<any>(null);
  const [loadError, setLoadError] = useState("");
  const [scannerError, setScannerError] = useState("");
  const [dashboardScanError, setDashboardScanError] = useState("");
  const [riskError, setRiskError] = useState("");
  const [notificationPermission, setNotificationPermission] = useState<NotificationPermission | "unsupported">(
    () => "Notification" in window ? Notification.permission : "unsupported"
  );
  const [notificationStatus, setNotificationStatus] = useState("");
  const [retryCount, setRetryCount] = useState(0);
  const seenSignalKeys = useRef(new Set<string>());
  const initialScanComplete = useRef(false);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [isStandalone, setIsStandalone] = useState(() => window.matchMedia("(display-mode: standalone)").matches);
  const [showWelcome, setShowWelcome] = useState(() => !window.matchMedia("(display-mode: standalone)").matches);
  const [showInstallGuide, setShowInstallGuide] = useState(false);

  useEffect(() => {
    localStorage.removeItem("marketmind_access_token");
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
    let cancelled = false;
    setLoadError("");
    setApiHealth(null);
    setApiHealthError("");
    apiJson<ApiHealth>("/api/health")
      .then(health => {
        if (cancelled) return;
        setApiHealth(health);
      })
      .catch(error => {
        if (cancelled) return;
        setApiHealthError(error instanceof Error ? error.message : "Unable to reach MarketMind API.");
      });
    apiJson<Dashboard>("/api/dashboard")
      .then(data => {
        if (cancelled) return;
        setDashboard(data);
        setLoadError("");
      })
      .catch(error => {
        if (cancelled) return;
        setDashboard(null);
        setLoadError(error instanceof Error ? error.message : "Unable to reach MarketMind API.");
      });
    return () => { cancelled = true; };
  }, [retryCount]);

  useEffect(() => {
    if (active !== "Intraday" && active !== "Swing") return;
    let cancelled = false;
    setScannerError("");
    apiJson<any>(active === "Intraday" ? "/api/scanner/intraday" : "/api/scanner/swing")
      .then(data => {
        if (cancelled) return;
        setSignals(data.opportunities || []);
        setScannerError(data.message || "");
      })
      .catch(error => {
        if (cancelled) return;
        setSignals([]);
        setScannerError(error instanceof Error ? error.message : "Scanner API is unavailable.");
      });
    return () => { cancelled = true; };
  }, [active, retryCount]);

  useEffect(() => {
    if (active !== "Dashboard") return;
    let cancelled = false;
    const scanForDashboard = async () => {
      if (document.visibilityState !== "visible") return;
      try {
        const result = await apiJson<{ opportunities: MarketSignal[]; message?: string | null }>("/api/scanner/intraday");
        if (cancelled) return;
        const opportunities = result.opportunities || [];
        setDashboardSignals(opportunities);
        setDashboardScanError(result.message || "");
        const currentKeys = opportunities.map(signal => `${signal.strategy}:${signal.symbol}:${new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" })}`);
        if (!initialScanComplete.current) {
          currentKeys.forEach(key => seenSignalKeys.current.add(key));
          initialScanComplete.current = true;
          return;
        }
        for (const signal of opportunities) {
          const key = `${signal.strategy}:${signal.symbol}:${new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Kolkata" })}`;
          if (seenSignalKeys.current.has(key)) continue;
          seenSignalKeys.current.add(key);
          if (notificationPermission === "granted") {
            try {
              const title = `MarketMind AI: ${signal.strategy} setup`;
              const body = `${signal.symbol} · ${signal.direction} · Entry ₹${signal.entry} · Score ${signal.score}`;
              const registration = await navigator.serviceWorker.getRegistration();
              if (registration) {
                await registration.showNotification(title, { body, icon: "/marketmind-icon.svg", tag: key });
              } else {
                new Notification(title, { body, icon: "/marketmind-icon.svg" });
              }
            } catch (error) {
              console.error("Could not display market alert", error);
            }
          }
        }
      } catch (error) {
        if (!cancelled) setDashboardScanError(error instanceof Error ? error.message : "Market scan is unavailable.");
      }
    };
    void scanForDashboard();
    const intervalId = window.setInterval(() => { void scanForDashboard(); }, 5 * 60 * 1000);
    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [active, notificationPermission, retryCount]);

  async function enableBrowserNotifications() {
    if (!("Notification" in window)) {
      setNotificationPermission("unsupported");
      setNotificationStatus("This browser does not support notifications.");
      return;
    }
    try {
      const permission = await Notification.requestPermission();
      setNotificationPermission(permission);
      setNotificationStatus(
        permission === "granted"
          ? "Browser alerts are enabled while MarketMind is open."
          : "Allow notifications in your browser settings to receive alerts."
      );
    } catch (error) {
      setNotificationStatus(error instanceof Error ? error.message : "Could not enable browser notifications.");
    }
  }

  async function calculateRisk() {
    setRiskError("");
    try {
      const result = await apiJson<any>("/api/risk/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(risk),
      });
      setRiskResult(result);
    } catch (error) {
      setRiskResult(null);
      setRiskError(error instanceof Error ? error.message : "Risk calculation is unavailable.");
    }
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
          <div className="status"><span className={`dot ${apiHealth ? (apiHealth.data_mode === "demo" ? "demo" : "live") : ""}`}/>{apiHealth ? `API ONLINE · ${apiHealth.data_mode.toUpperCase()} MODE` : apiHealthError ? "API OFFLINE" : "CONNECTING"}</div>
          <button
            className="icon-button"
            aria-label={notificationPermission === "granted" ? "Browser notifications enabled" : "Enable browser notifications"}
            title={notificationPermission === "granted" ? "Browser notifications enabled" : "Enable browser notifications"}
            onClick={enableBrowserNotifications}
          ><Bell size={19}/></button>
          {!isStandalone && <button className="install-button" onClick={installApp}>Install app</button>}
        </header>

        {loadError && <div className="alert connection-alert" role="status"><span>{loadError}</span><button className="secondary-button" onClick={() => setRetryCount(count => count + 1)}>Retry</button></div>}
        {notificationStatus && <div className="alert" role="status">{notificationStatus}</div>}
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
            <article className="card"><div className="card-label">Market regime</div><strong>{dashboard?.market_regime || "—"}</strong></article>
            <article className="card"><div className="card-label">Stocks analysed</div><strong>{dashboard?.stocks_analysed ?? "—"}</strong></article>
            <article className="card"><div className="card-label">Qualified signals</div><strong>{dashboard?.qualified_signals ?? "—"}</strong></article>
            <article className="card"><div className="card-label">Data status</div><strong className="small">{dashboard?.market_data || (loadError ? "API UNAVAILABLE" : "CONNECTING")}</strong></article>
          </section>
          <article className="card opportunities">
            <div className="section-head"><div><p className="eyebrow">CURRENT SCAN</p><h2>High-quality opportunities</h2></div></div>
            {dashboardSignals.length > 0 ? <div className="table">{dashboardSignals.map(signal => (
              <article className="signal-row" key={`${signal.strategy}:${signal.symbol}`}>
                <div><strong>{signal.symbol}</strong><span>{signal.direction} · {signal.strategy}</span></div>
                <div><span>Entry</span><strong>₹{signal.entry}</strong></div>
                <div><span>Stop</span><strong>₹{signal.stop_loss}</strong></div>
                <div><span>R/R</span><strong>{signal.risk_reward}</strong></div>
                <div><span>Score</span><strong>{signal.score}</strong></div>
              </article>
            ))}</div> :
              <div className="empty"><BarChart3 size={28}/><strong>{loadError || dashboardScanError ? "MARKET DATA IS NOT CONNECTED." : "NO HIGH-QUALITY OPPORTUNITY FOUND."}</strong><span>{loadError || dashboardScanError || "The scanner refreshes every five minutes while this page is open."}</span></div>}
          </article>
        </>}

        {(active === "Intraday" || active === "Swing") && (
          <section className="card table-card">
            <div className="section-head"><div><p className="eyebrow">{active.toUpperCase()} SCANNER</p><h2>Ranked opportunities</h2></div><span className="badge">{dashboard?.data_mode?.toUpperCase() || (loadError ? "OFFLINE" : "CONNECTING")}</span></div>
            {signals.length === 0 ? <div className="empty"><strong>{scannerError || "NO HIGH-QUALITY OPPORTUNITY FOUND."}</strong></div> :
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
            {riskError && <div className="alert" role="status">{riskError}</div>}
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
