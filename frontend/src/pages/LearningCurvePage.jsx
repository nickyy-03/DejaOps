import { useEffect, useState } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { CheckCircle2, Loader2, Play, TrendingUp, XCircle } from 'lucide-react'
import { api } from '../api/client'

export function LearningCurvePage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const runReplay = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.getLearningCurveReplay()
      setData(res)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    runReplay()
  }, [])

  const chartData = (data?.stages || []).map((s) => ({
    name: s.stage_label,
    quality: s.recommendation_quality,
    confidence: s.confidence_pct,
    facts: s.memory_growth.facts,
    observations: s.memory_growth.observations,
    mentalModels: s.memory_growth.mental_models,
  }))

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400 mb-1">
            <TrendingUp className="h-4 w-4" /> HINDSIGHT LEARNING CURVE REPLAY
          </div>
          <h2 className="text-base font-semibold text-white">
            Alert #1 → Alert #5 → Alert #20 Progression
          </h2>
          <p className="text-xs text-slate-400">
            Replays live triage across early, mid-curve, and mature memory stages to measure how Hindsight observations & runbook outcomes improve decisions.
          </p>
        </div>
        <button
          onClick={runReplay}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold disabled:opacity-50"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
          {loading ? 'Replaying #1, #5, #20...' : 'Re-run Live Replay'}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-500/40 bg-rose-950/30 p-4 text-xs text-rose-300">
          Failed to run replay: {error}
        </div>
      )}

      {loading && !data ? (
        <div className="py-16 flex flex-col items-center justify-center gap-3 text-xs text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin text-cyan-400" />
          <span>Running live Hindsight + Groq replay across Alerts #1, #5, and #20...</span>
        </div>
      ) : (
        data && (
          <>
            {/* Charts */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <h3 className="text-xs font-semibold text-white mb-1">
                  Recommendation Quality & Confidence (%)
                </h3>
                <p className="text-[11px] text-slate-400 mb-4">
                  Early generic guesses vs. mature cited, trap-aware briefings
                </p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#020617',
                          borderColor: '#1e293b',
                          fontSize: '12px',
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: '11px' }} />
                      <Line
                        type="monotone"
                        dataKey="quality"
                        name="Recommendation Quality"
                        stroke="#06b6d4"
                        strokeWidth={2.5}
                        dot={{ r: 5 }}
                      />
                      <Line
                        type="monotone"
                        dataKey="confidence"
                        name="Agent Confidence %"
                        stroke="#10b981"
                        strokeWidth={2.5}
                        dot={{ r: 5 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <h3 className="text-xs font-semibold text-white mb-1">
                  Hindsight Memory Growth Over Time
                </h3>
                <p className="text-[11px] text-slate-400 mb-4">
                  Atomic facts, consolidated observations, and mental models in bank{' '}
                  <span className="font-mono text-cyan-300">{data.bank_id}</span>
                </p>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={chartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#020617',
                          borderColor: '#1e293b',
                          fontSize: '12px',
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: '11px' }} />
                      <Area
                        type="monotone"
                        dataKey="facts"
                        name="Facts (World + Experience)"
                        stroke="#38bdf8"
                        fill="#38bdf8"
                        fillOpacity={0.18}
                      />
                      <Area
                        type="monotone"
                        dataKey="observations"
                        name="Consolidated Observations"
                        stroke="#10b981"
                        fill="#10b981"
                        fillOpacity={0.25}
                      />
                      <Area
                        type="monotone"
                        dataKey="mentalModels"
                        name="Mental Models"
                        stroke="#a855f7"
                        fill="#a855f7"
                        fillOpacity={0.3}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Stage Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {data.stages.map((s) => (
                <div
                  key={s.alert_number}
                  className={`rounded-xl border p-4 space-y-3 ${
                    s.trap_avoided
                      ? 'border-emerald-500/35 bg-slate-900/80'
                      : 'border-slate-800 bg-slate-900/60'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-mono font-bold text-cyan-300">
                      {s.stage_label}
                    </span>
                    {s.trap_avoided ? (
                      <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                        <CheckCircle2 className="h-3 w-3" /> RB-12 Trap Avoided
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-[10px] font-mono px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30">
                        <XCircle className="h-3 w-3" /> No Trap Awareness
                      </span>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-center">
                    <div className="rounded-lg bg-slate-950/80 border border-slate-800 p-2">
                      <div className="text-[10px] font-mono text-slate-400">Quality</div>
                      <div className="text-lg font-bold text-cyan-300">{s.recommendation_quality}%</div>
                    </div>
                    <div className="rounded-lg bg-slate-950/80 border border-slate-800 p-2">
                      <div className="text-[10px] font-mono text-slate-400">Confidence</div>
                      <div className="text-lg font-bold text-emerald-300">{s.confidence_pct}%</div>
                    </div>
                  </div>

                  <div className="text-xs">
                    <div className="text-[10px] font-mono uppercase text-slate-400 mb-1">
                      Top Ranked Recommendation
                    </div>
                    <div className="text-slate-200 font-medium">
                      {s.top_runbook ? `[${s.top_runbook}] ` : ''}
                      {s.top_action}
                    </div>
                  </div>

                  <div className="text-[11px] font-mono text-slate-400 flex flex-wrap gap-1.5 pt-2 border-t border-slate-800">
                    <span>Facts: {s.memory_growth.facts}</span>
                    <span>· Obs: {s.memory_growth.observations}</span>
                    <span>· Recalled: {s.recalled_count}</span>
                  </div>

                  {s.cited_incidents?.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {s.cited_incidents.map((id) => (
                        <span
                          key={id}
                          className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/25"
                        >
                          {id}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </>
        )
      )}
    </div>
  )
}
