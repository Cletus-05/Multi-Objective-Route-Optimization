import { useEffect, useState } from "react";

import Controls from "./components/Controls.jsx";
import Header from "./components/Header.jsx";
import MapView from "./components/MapView.jsx";
import MetricsPanel from "./components/MetricsPanel.jsx";
import RouteList from "./components/RouteList.jsx";
import StatusBar from "./components/StatusBar.jsx";
import TradeOffChart from "./components/TradeOffChart.jsx";
import { checkHealth } from "./services/api.js";
import styles from "./App.module.css";
import { useRoutes } from "./hooks/useRoutes.js";

export default function App() {
  const {
    routes,
    selectedRoute,
    hoveredRoute,
    activeRoute,
    loading,
    error,
    meta,
    tradeOffSummary,
    isDemoMode,
    search,
    selectRoute,
    hoverRoute,
  } = useRoutes();

  const [serverStatus, setServerStatus] = useState("checking");
  const [showTradeOff, setShowTradeOff] = useState(false);

  // ── FIXED: health poll that keeps retrying until ready ──
  useEffect(() => {
    let cancelled = false;

    const poll = async () => {
      if (cancelled) return;
      try {
        const data = await checkHealth();
        if (cancelled) return;

        if (data.graph_loaded) {
          setServerStatus("ready");
          // stop polling — we are ready
        } else {
          setServerStatus("loading");
          setTimeout(poll, 2000); // retry every 2s while graph is loading
        }
      } catch {
        if (cancelled) return;
        setServerStatus("offline");
        setTimeout(poll, 5000); // retry every 5s if server is unreachable
      }
    };

    poll();

    return () => {
      cancelled = true;
    }; // cleanup on unmount
  }, []);

  return (
    <div className={styles.app}>
      <div className={styles.scanline} />

      <Header serverStatus={serverStatus} />

      {isDemoMode && (
        <div className={styles.demoBanner}>
          <span className={styles.demoBannerIcon}>◈</span>
          <span>
            <strong>Demo Mode</strong> — Backend unavailable. Showing sample
            Kochi routes. Start the FastAPI server for real AI-optimized routes.
          </span>
        </div>
      )}

      <div className={styles.main}>
        {/* ══ Left sidebar ════════════════════════ */}
        <aside className={styles.sidebar}>
          <Controls
            onSearch={search}
            loading={loading}
            serverStatus={serverStatus}
          />

          <div className={styles.resultsSection}>
            {loading && <LoadingState />}

            {error && !loading && <ErrorState message={error} />}

            {!loading && routes.length > 0 && (
              <>
                <ComputationBadge
                  meta={meta}
                  isDemoMode={isDemoMode}
                  showTradeOff={showTradeOff}
                  onToggleTradeOff={() => setShowTradeOff((v) => !v)}
                />

                {showTradeOff ? (
                  <TradeOffChart routes={routes} />
                ) : (
                  <RouteList
                    routes={routes}
                    selectedRoute={selectedRoute}
                    hoveredRoute={hoveredRoute}
                    onSelect={selectRoute}
                    onHover={hoverRoute}
                  />
                )}
              </>
            )}

            {!loading && !error && routes.length === 0 && <EmptyHint />}
          </div>
        </aside>

        {/* ══ Map ═════════════════════════════════ */}
        <main className={styles.mapArea}>
          <MapView
            routes={routes}
            selectedRoute={selectedRoute}
            hoveredRoute={hoveredRoute}
            onSelectRoute={selectRoute}
            loading={loading}
          />
        </main>

        {/* ══ Right metrics panel ══════════════════ */}
        {activeRoute && (
          <aside className={styles.metricsPanel}>
            <MetricsPanel
              route={activeRoute}
              allRoutes={routes}
              tradeOffSummary={tradeOffSummary}
            />
          </aside>
        )}
      </div>

      <StatusBar
        routeCount={routes.length}
        loading={loading}
        serverStatus={serverStatus}
        computationMeta={meta}
        isDemoMode={isDemoMode}
      />
    </div>
  );
}

/* ═══════════════════════════════════════════════════════════════════
   Sub-components
═══════════════════════════════════════════════════════════════════ */

function LoadingState() {
  const steps = [
    "Building transport graph…",
    "Running NSGA-II (Pareto front)…",
    "ACO exploring alternative paths…",
    "GNN weighting edges dynamically…",
    "Selecting optimal route set…",
  ];
  const [step, setStep] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setStep((s) => (s + 1) % steps.length), 1300);
    return () => clearInterval(t);
  }, []);
  return (
    <div className={styles.loadingState}>
      <div className={styles.loadingRing} />
      <span className={styles.loadingText}>{steps[step]}</span>
      <div className={styles.loadingDots}>
        {steps.map((_, i) => (
          <span
            key={i}
            className={styles.loadingDot}
            style={{
              opacity: i <= step ? 1 : 0.15,
              background: i <= step ? "var(--accent-cyan)" : "var(--bg-4)",
            }}
          />
        ))}
      </div>
    </div>
  );
}

function ErrorState({ message }) {
  return (
    <div className={styles.errorState}>
      <span className={styles.errorIcon}>⚠</span>
      <div>
        <div className={styles.errorTitle}>Computation Failed</div>
        <div className={styles.errorText}>{message}</div>
      </div>
    </div>
  );
}

function EmptyHint() {
  return (
    <div className={styles.emptyHint}>
      <span className={styles.emptyHintIcon}>◈</span>
      <span>
        Select origin &amp; destination, choose a priority, then click{" "}
        <strong>FIND OPTIMAL ROUTES</strong>
      </span>
    </div>
  );
}

function ComputationBadge({
  meta,
  isDemoMode,
  showTradeOff,
  onToggleTradeOff,
}) {
  if (!meta) return null;
  return (
    <div className={styles.computationBadge}>
      <div className={styles.badgeLeft}>
        <span
          className={styles.badgeDot}
          style={{
            background: isDemoMode
              ? "var(--accent-amber)"
              : "var(--accent-green)",
          }}
        />
        <span>
          {meta.count} routes
          {isDemoMode ? " (demo)" : ` · ${meta.time_ms.toFixed(0)} ms`}
        </span>
      </div>
      <button
        className={`${styles.viewToggle} ${showTradeOff ? styles.viewToggleActive : ""}`}
        onClick={onToggleTradeOff}
        title={showTradeOff ? "Show route cards" : "Show trade-off comparison"}
      >
        {showTradeOff ? "≡ Cards" : "⇌ Compare"}
      </button>
    </div>
  );
}
