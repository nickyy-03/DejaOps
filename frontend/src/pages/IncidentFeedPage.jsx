import { useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Clock,
  Flame,
  GitCommit,
  Loader2,
  PlayCircle,
  Plus,
  Send,
  ShieldAlert,
} from 'lucide-react'

const SEV_STYLES = {
  SEV1: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
  SEV2: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  SEV3: 'bg-sky-500/15 text-sky-300 border-sky-500/40',
}

export function IncidentFeedPage({
  overview,
  loading,
  busySimulate,
  onSimulateHero,
  onSimulateAlert,
  onIngestCustom,
  onOpenIncident,
}) {
  const [ledgerTab, setLedgerTab] = useState('active') // 'active' | 'historical' | 'deployments' | 'runbooks'
  const [selectedDemoNum, setSelectedDemoNum] = useState(20)
  const [showCustomForm, setShowCustomForm] = useState(false)
  const [customForm, setCustomForm] = useState({
    service: 'checkout-api',
    severity: 'SEV1',
    alert_text: '',
    error_logs: '',
    recent_deploy_hint: '',
  })

  const active = overview?.active_incidents || []
  const historical = overview?.historical_incidents || []
  const deployments = overview?.deployments || []
  const runbooks = overview?.runbooks || []
  const demoAlerts = overview?.demo_alerts || []

  const handleCustomSubmit = (e) => {
    e.preventDefault()
    if (!customForm.alert_text.trim()) return
    onIngestCustom(customForm)
  }

  return (
    <div className="space-y-6">
      {/* Hero Action Bar */}
      <div className="rounded-xl border border-slate-800 bg-gradient-to-r from-slate-900 via-slate-900 to-cyan-950/30 p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-[10px] font-mono uppercase tracking-wider px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                Northwind Pay · Live On-Call Triage
              </span>
              <span className="text-[11px] font-mono text-slate-400">
                {historical.length} historical incidents · {deployments.length} deploys · {runbooks.length} runbooks seeded
              </span>
            </div>
            <h2 className="text-base font-semibold text-white">
              Simulate an incoming production alert or ingest a custom incident
            </h2>
            <p className="text-xs text-slate-400">
              Every alert runs side-by-side: Stateless LLM (Memory OFF) vs. Hindsight Persistent Memory (Memory ON).
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              onClick={onSimulateHero}
              disabled={busySimulate}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-md shadow-rose-950/40 disabled:opacity-50"
            >
              {busySimulate ? <Loader2 className="h-4 w-4 animate-spin" /> : <Flame className="h-4 w-4" />}
              Simulate Hero Alert (HikariPool SEV1)
            </button>

            <div className="flex items-center gap-1.5 bg-slate-950 border border-slate-800 rounded-lg p-1">
              <select
                value={selectedDemoNum}
                onChange={(e) => setSelectedDemoNum(Number(e.target.value))}
                className="bg-transparent text-xs text-slate-200 px-2 py-1 focus:outline-none max-w-[230px]"
              >
                {demoAlerts.map((a) => (
                  <option key={a.alert_number} value={a.alert_number} className="bg-slate-900">
                    #{a.alert_number} [{a.service}] {a.title.slice(0, 38)}
                  </option>
                ))}
              </select>
              <button
                onClick={() => onSimulateAlert(selectedDemoNum)}
                disabled={busySimulate}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium disabled:opacity-50"
              >
                <PlayCircle className="h-3.5 w-3.5" /> Run
              </button>
            </div>

            <button
              onClick={() => setShowCustomForm((v) => !v)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-medium border border-slate-700"
            >
              <Plus className="h-3.5 w-3.5" /> Custom Alert
            </button>
          </div>
        </div>

        {showCustomForm && (
          <form onSubmit={handleCustomSubmit} className="mt-4 pt-4 border-t border-slate-800 space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] font-mono text-slate-400 mb-1">Service</label>
                <select
                  value={customForm.service}
                  onChange={(e) => setCustomForm({ ...customForm, service: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200"
                >
                  {['checkout-api', 'payments-db', 'auth-service', 'redis-cache', 'kafka-ledger', 'notification-worker'].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-mono text-slate-400 mb-1">Severity</label>
                <select
                  value={customForm.severity}
                  onChange={(e) => setCustomForm({ ...customForm, severity: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200"
                >
                  {['SEV1', 'SEV2', 'SEV3'].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-mono text-slate-400 mb-1">Recent Deploy Hint (optional)</label>
                <input
                  value={customForm.recent_deploy_hint}
                  onChange={(e) => setCustomForm({ ...customForm, recent_deploy_hint: e.target.value })}
                  placeholder="e.g. checkout-api v2.44.0 10m ago"
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200"
                />
              </div>
            </div>
            <input
              required
              value={customForm.alert_text}
              onChange={(e) => setCustomForm({ ...customForm, alert_text: e.target.value })}
              placeholder="Alert summary (e.g. checkout-api p99 latency > 4s, errors: HikariPool-1 - Connection is not available)"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-200"
            />
            <textarea
              rows={3}
              value={customForm.error_logs}
              onChange={(e) => setCustomForm({ ...customForm, error_logs: e.target.value })}
              placeholder="Paste stack trace / Grafana snippet / error logs (secrets & PII are auto-redacted before Hindsight retain)..."
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs font-mono text-slate-200"
            />
            <div className="flex justify-end">
              <button
                type="submit"
                disabled={busySimulate}
                className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" /> Ingest & Investigate
              </button>
            </div>
          </form>
        )}
      </div>

      {/* Sub-tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-2 text-xs">
        {[
          { id: 'active', label: `Live Alerts (${active.length})` },
          { id: 'historical', label: `Historical Incidents (${historical.length})` },
          { id: 'deployments', label: `Deployments (${deployments.length})` },
          { id: 'runbooks', label: `Runbooks (${runbooks.length})` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setLedgerTab(t.id)}
            className={`px-3 py-1.5 rounded-lg font-medium transition-colors ${
              ledgerTab === t.id
                ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-900'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 flex items-center justify-center gap-2 text-xs text-slate-400">
          <Loader2 className="h-4 w-4 animate-spin" /> Loading Northwind Pay telemetry...
        </div>
      ) : (
        <>
          {ledgerTab === 'active' && (
            <div className="space-y-3">
              {active.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-800 bg-slate-900/40 p-10 text-center space-y-3">
                  <ShieldAlert className="h-8 w-8 text-cyan-400 mx-auto" />
                  <div className="text-sm font-medium text-white">No live alerts ingested yet</div>
                  <p className="text-xs text-slate-400 max-w-md mx-auto">
                    Click <strong>Simulate Hero Alert</strong> above (or <strong>Demo Mode</strong> in the header) to watch DéjàOps compare stateless LLM advice vs. Hindsight memory.
                  </p>
                </div>
              ) : (
                active.map((inc) => (
                  <div
                    key={inc.incident_id}
                    onClick={() => onOpenIncident(inc)}
                    className="cursor-pointer rounded-xl border border-slate-800 bg-slate-900/70 hover:border-cyan-500/50 p-4 transition-colors"
                  >
                    <div className="flex flex-wrap items-center gap-2 mb-1.5">
                      <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${SEV_STYLES[inc.severity] || SEV_STYLES.SEV2}`}>
                        {inc.severity}
                      </span>
                      <span className="text-xs font-mono text-cyan-300">{inc.incident_id}</span>
                      <span className="text-xs font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                        {inc.service}
                      </span>
                      <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800/80 text-slate-300 uppercase">
                        {inc.status.replace('_', ' ')}
                      </span>
                      <span className="ml-auto text-[11px] font-mono text-slate-400 flex items-center gap-1">
                        <Clock className="h-3 w-3" /> {inc.created_at.slice(0, 19).replace('T', ' ')}Z
                      </span>
                    </div>
                    <div className="text-sm font-semibold text-white mb-1">{inc.title}</div>
                    <div className="text-xs text-slate-400 font-mono truncate">{inc.error_signature}</div>
                  </div>
                ))
              )}
            </div>
          )}

          {ledgerTab === 'historical' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {historical.map((h) => (
                <div key={h.incident_id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`text-[10px] font-mono px-2 py-0.5 rounded border ${SEV_STYLES[h.severity] || SEV_STYLES.SEV2}`}>
                      {h.severity}
                    </span>
                    <span className="text-xs font-mono text-cyan-300">{h.incident_id}</span>
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">{h.service}</span>
                    <span className="ml-auto text-[11px] font-mono text-slate-400">{h.occurred_at.slice(0, 10)}</span>
                  </div>
                  <div className="text-xs font-semibold text-white">{h.title}</div>
                  <p className="text-xs text-slate-400">{h.resolution}</p>
                  <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono pt-1">
                    <span className="text-slate-300">Runbook: {h.runbook_used}</span>
                    <span
                      className={
                        h.runbook_outcome === 'failed'
                          ? 'text-rose-400'
                          : h.runbook_outcome === 'partially'
                          ? 'text-amber-400'
                          : 'text-emerald-400'
                      }
                    >
                      ({h.runbook_outcome})
                    </span>
                    <span className="text-slate-500 ml-auto">{h.engineer} · {h.time_to_resolve_min}m</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {ledgerTab === 'deployments' && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 font-mono text-[11px] border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-2.5">Deploy ID</th>
                    <th className="px-4 py-2.5">Service / Ver</th>
                    <th className="px-4 py-2.5">Day</th>
                    <th className="px-4 py-2.5">Change Summary</th>
                    <th className="px-4 py-2.5">Outcome</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {deployments.map((d) => (
                    <tr key={d.deploy_id} className="hover:bg-slate-900/90">
                      <td className="px-4 py-2.5 font-mono text-cyan-300">{d.deploy_id}</td>
                      <td className="px-4 py-2.5 font-mono text-slate-200">
                        <span className="inline-flex items-center gap-1">
                          <GitCommit className="h-3.5 w-3.5 text-slate-500" /> {d.service} {d.version}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-400">{d.day_of_week}</td>
                      <td className="px-4 py-2.5 text-slate-300">{d.change_summary}</td>
                      <td className="px-4 py-2.5 font-mono">
                        {d.followed_by_incident_id ? (
                          <span className="text-rose-300 bg-rose-500/15 border border-rose-500/30 px-2 py-0.5 rounded text-[10px]">
                            Triggered {d.followed_by_incident_id}
                          </span>
                        ) : (
                          <span className="text-emerald-400 text-[10px]">Clean</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {ledgerTab === 'runbooks' && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {runbooks.map((rb) => (
                <div
                  key={rb.runbook_id}
                  className={`rounded-xl border p-4 space-y-2 ${
                    rb.runbook_id === 'RB-12'
                      ? 'border-rose-500/40 bg-rose-950/20'
                      : 'border-slate-800 bg-slate-900/60'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono font-bold text-cyan-300">{rb.runbook_id}</span>
                    <span className="text-xs font-semibold text-white">{rb.title}</span>
                    <span className="ml-auto text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                      {rb.risk_level}
                    </span>
                  </div>
                  <p className="text-xs text-slate-300">{rb.summary}</p>
                  {rb.historical_warnings && (
                    <div className="flex items-start gap-1.5 text-[11px] text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded p-2">
                      <AlertTriangle className="h-3.5 w-3.5 shrink-0 mt-0.5" />
                      <span>{rb.historical_warnings}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
