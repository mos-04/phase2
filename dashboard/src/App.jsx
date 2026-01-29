import React, { useState, useEffect, useCallback } from 'react';

const API_BASE = process.env.REACT_APP_API_URL || '';

function useStats() {
  const [stats, setStats] = useState({ tps: { Tier1: 0, Tier2: 0, Tier3: 0, total: 0 }, latency_samples: [], target_tps: 105 });
  const [committees, setCommittees] = useState({});
  const [loading, setLoading] = useState(true);
  const fetchAll = useCallback(async () => {
    try {
      const [sRes, cRes] = await Promise.all([
        fetch(`${API_BASE}/api/stats`),
        fetch(`${API_BASE}/api/committees`),
      ]);
      if (sRes.ok) setStats(await sRes.json());
      if (cRes.ok) setCommittees(await cRes.json());
    } catch (e) {
      console.warn(e);
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => {
    fetchAll();
    const id = setInterval(fetchAll, 2000);
    return () => clearInterval(id);
  }, [fetchAll]);
  return { stats, committees, loading, refresh: fetchAll };
}

function App() {
  const { stats, committees, loading, refresh } = useStats();
  const [txResult, setTxResult] = useState(null);
  const [injectFault, setInjectFault] = useState(false);
  const [form, setForm] = useState({ domain: 'healthcare', urgency: 0.95, value: 100, sender_id: 'alice' });

  const submitTx = async (payload) => {
    const body = payload || form;
    setTxResult(null);
    try {
      const url = (API_BASE ? API_BASE.replace(/\/$/, '') + '/api/submit_tx' : '/api/submit_tx');
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(`API ${res.status}: ${res.statusText}`);
      const data = await res.json();
      setTxResult(data);
      refresh();
    } catch (e) {
      setTxResult({
        error: (e.message || 'Failed to fetch') + '. Is the API running? (python main.py with PYTHONPATH=.)',
      });
    }
  };

  const demoPayloads = [
    { domain: 'healthcare', urgency: 0.95, value: 100, sender_id: 'alice_health', label: 'Cardiac (T1)' },
    { domain: 'finance', urgency: 0.98, value: 5000, sender_id: 'bob_hft', label: 'HFT (T1)' },
    { domain: 'iot', urgency: 0.2, value: 1, sender_id: 'sensor_iot', label: 'IoT (T3)' },
  ];

  const tps = stats.tps || {};
  const total = tps.total || 0;
  const tier1 = tps.Tier1 || 0;
  const tier2 = tps.Tier2 || 0;
  const tier3 = tps.Tier3 || 0;
  const target = stats.target_tps || 105;
  const latencySamples = (stats.latency_samples || []).filter(s => s.tier === 'Tier1');
  const avgLatency = latencySamples.length
    ? (latencySamples.reduce((a, s) => a + s.latency_ms, 0) / latencySamples.length).toFixed(0)
    : '—';

  return (
    <div style={styles.root}>
      <header style={styles.header}>
        <h1>AS2-CAMTC Dashboard</h1>
        <p style={styles.tagline}>Multi-tier PBFT • ML priority • 105 TPS • Tier1 ~487ms</p>
      </header>

      <section style={styles.section}>
        <h2 style={styles.h2}>Real-time TPS</h2>
        <div style={styles.tpsGrid}>
          <div style={styles.tpsCard}>
            <span style={styles.tpsValue}>{total}</span>
            <span style={styles.tpsLabel}>Total</span>
            <span style={styles.tpsTarget}>/ {target}</span>
          </div>
          <div style={styles.tpsCard}>
            <span style={styles.tpsValue}>{tier1}</span>
            <span style={styles.tpsLabel}>Tier1</span>
            <span style={styles.tpsTarget}>~45</span>
          </div>
          <div style={styles.tpsCard}>
            <span style={styles.tpsValue}>{tier2}</span>
            <span style={styles.tpsLabel}>Tier2</span>
            <span style={styles.tpsTarget}>~35</span>
          </div>
          <div style={styles.tpsCard}>
            <span style={styles.tpsValue}>{tier3}</span>
            <span style={styles.tpsLabel}>Tier3</span>
            <span style={styles.tpsTarget}>~25</span>
          </div>
        </div>
        <div style={styles.bar}>
          <div style={{ ...styles.barFill, width: `${Math.min(100, (total / target) * 100)}%` }} />
        </div>
      </section>

      <section style={styles.section}>
        <h2 style={styles.h2}>Latency (Tier1 target 487ms)</h2>
        <div style={styles.latencyBox}>
          <span style={styles.latencyValue}>{avgLatency}</span>
          <span style={styles.latencyLabel}>ms avg</span>
        </div>
      </section>

      <section style={styles.section}>
        <h2 style={styles.h2}>Committees — Green = quorate, Red = faulty</h2>
        <div style={styles.committeeGrid}>
          {Object.entries(committees).map(([tier, data]) => {
            const quorate = data && data.quorate;
            const members = (data && data.members) || [];
            return (
              <div
                key={tier}
                style={{
                  ...styles.committeeCard,
                  borderColor: quorate ? '#22c55e' : '#ef4444',
                  background: quorate ? 'rgba(34,197,94,0.06)' : 'rgba(239,68,68,0.06)',
                }}
              >
                <span style={styles.committeeTier}>{tier}</span>
                <span style={styles.committeeNodes}>{members.join(', ')}</span>
                <span style={{ ...styles.quorumBadge, background: quorate ? '#22c55e' : '#ef4444' }}>
                  {quorate ? 'Quorate' : 'Faulty'}
                </span>
              </div>
            );
          })}
        </div>
      </section>

      <section style={styles.section}>
        <h2 style={styles.h2}>ML Tier Classifier — demo</h2>
        <div style={styles.demoButtons}>
          {demoPayloads.map((p) => (
            <button key={p.sender_id} style={styles.demoBtn} onClick={() => submitTx(p)}>
              {p.label}
            </button>
          ))}
        </div>
      </section>

      <section style={styles.section}>
        <h2 style={styles.h2}>Submit TX (ML classifier → tier)</h2>
        <div style={styles.form}>
          <label>Domain</label>
          <select value={form.domain} onChange={e => setForm(f => ({ ...f, domain: e.target.value }))}>
            <option value="healthcare">healthcare</option>
            <option value="finance">finance</option>
            <option value="iot">iot</option>
            <option value="supply">supply</option>
            <option value="gaming">gaming</option>
          </select>
          <label>Urgency (0–1)</label>
          <input type="number" min={0} max={1} step={0.01} value={form.urgency} onChange={e => setForm(f => ({ ...f, urgency: +e.target.value }))} />
          <label>Value</label>
          <input type="number" value={form.value} onChange={e => setForm(f => ({ ...f, value: +e.target.value }))} />
          <label>Sender</label>
          <input value={form.sender_id} onChange={e => setForm(f => ({ ...f, sender_id: e.target.value }))} />
          <button style={styles.button} onClick={() => submitTx()}>Submit TX</button>
        </div>
        {txResult && (
          <div style={styles.result}>
            {txResult.error ? (
              <span style={{ color: '#ef4444' }}>{txResult.error}</span>
            ) : (
              <>
                <div style={styles.mlResult}>
                  <span style={styles.mlTier}>{txResult.assigned_tier || txResult.tier}</span>
                  <span style={styles.mlConf}>{(txResult.confidence != null ? txResult.confidence * 100 : 0).toFixed(0)}%</span>
                  <span style={styles.mlLatency}>{txResult.latency || txResult.latency_ms + ' ms'}</span>
                </div>
                {txResult.tier_probs && (
                  <p style={styles.probs}>Tier probs: T1={txResult.tier_probs[0]?.toFixed(2)}, T2={txResult.tier_probs[1]?.toFixed(2)}, T3={txResult.tier_probs[2]?.toFixed(2)}</p>
                )}
                <pre style={styles.pre}>{JSON.stringify(txResult, null, 2)}</pre>
              </>
            )}
          </div>
        )}
      </section>

      <section style={styles.section}>
        <h2 style={styles.h2}>Byzantine fault demo</h2>
        <button style={styles.btnSecondary} onClick={() => setInjectFault(!injectFault)}>
          {injectFault ? 'Fault injected (recovery < 2s)' : 'Inject fault'}
        </button>
      </section>

      {loading && <div style={styles.loading}>Loading…</div>}
    </div>
  );
}

const styles = {
  root: {
    fontFamily: 'system-ui, sans-serif',
    maxWidth: 880,
    margin: '0 auto',
    padding: 28,
    background: '#0f172a',
    color: '#e2e8f0',
    minHeight: '100vh',
  },
  header: { marginBottom: 28 },
  tagline: { margin: '4px 0 0', fontSize: 13, color: '#94a3b8' },
  section: { marginBottom: 24, padding: 20, background: '#1e293b', borderRadius: 10 },
  h2: { margin: '0 0 16px', fontSize: 16, fontWeight: 600 },
  tpsGrid: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 12 },
  tpsCard: { padding: 16, background: '#334155', borderRadius: 8, textAlign: 'center' },
  tpsValue: { display: 'block', fontSize: 26, fontWeight: 700 },
  tpsLabel: { display: 'block', fontSize: 11, color: '#94a3b8', marginTop: 2 },
  tpsTarget: { fontSize: 11, color: '#64748b' },
  bar: { height: 6, background: '#334155', borderRadius: 4, overflow: 'hidden' },
  barFill: { height: '100%', background: 'linear-gradient(90deg,#3b82f6,#22c55e)', transition: 'width 0.3s' },
  latencyBox: { padding: 20, background: '#334155', borderRadius: 8, textAlign: 'center' },
  latencyValue: { fontSize: 28, fontWeight: 700 },
  latencyLabel: { display: 'block', fontSize: 12, color: '#94a3b8' },
  committeeGrid: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14 },
  committeeCard: {
    padding: 14,
    border: '2px solid',
    borderRadius: 8,
  },
  committeeTier: { display: 'block', fontWeight: 700, marginBottom: 6 },
  committeeNodes: { display: 'block', fontSize: 12, color: '#94a3b8', marginBottom: 8 },
  quorumBadge: { fontSize: 11, fontWeight: 600, color: '#fff', padding: '3px 8px', borderRadius: 4 },
  form: { display: 'grid', gridTemplateColumns: 'auto 1fr', gap: 8, alignItems: 'center', maxWidth: 380 },
  button: { gridColumn: 2, padding: '10px 18px', background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, cursor: 'pointer', fontWeight: 600 },
  btnSecondary: { padding: '10px 18px', background: '#475569', color: '#fff', border: 'none', borderRadius: 8, cursor: 'pointer' },
  demoButtons: { display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 12 },
  demoBtn: { padding: '10px 16px', background: '#334155', color: '#e2e8f0', border: '1px solid #475569', borderRadius: 8, cursor: 'pointer', fontSize: 13 },
  result: { marginTop: 12, padding: 12, background: '#334155', borderRadius: 8, fontSize: 12 },
  mlResult: { display: 'flex', gap: 12, alignItems: 'center', marginBottom: 8 },
  mlTier: { fontWeight: 700, color: '#22c55e' },
  mlConf: { color: '#94a3b8' },
  mlLatency: { color: '#64748b', fontSize: 11 },
  probs: { margin: '4px 0', fontSize: 11, color: '#94a3b8' },
  pre: { margin: 0, overflow: 'auto' },
  loading: { position: 'fixed', top: 12, right: 12, background: '#3b82f6', color: '#fff', padding: '6px 12px', borderRadius: 6, fontSize: 12 },
};

export default App;
