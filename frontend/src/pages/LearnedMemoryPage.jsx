import { useEffect, useState } from 'react'
import { Brain, BookOpen, CheckCircle2, Layers, Loader2, RefreshCw, ShieldCheck, Sparkles } from 'lucide-react'
import { api } from '../api/client'
import { StatusBanners } from '../components/StatusBanners'

export function LearnedMemoryPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const res = await api.getLearnedMemory()
      setData(res)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleRefresh = async () => {
    setRefreshing(true)
    try {
      await api.refreshMemory()
      await load()
    } finally {
      setRefreshing(false)
    }
  }

  if (loading && !data) {
    return (
      <div className="py-16 flex items-center justify-center gap-2 text-xs text-slate-400">
        <Loader2 className="h-5 w-5 animate-spin text-cyan-400" /> Loading Hindsight Mental Models & Observations...
      </div>
    )
  }

  const counts = data?.counts || {}

  return (
    <div className="space-y-6">
      <StatusBanners
        memoryStatus={data?.status}
        degraded={data?.status === 'unavailable'}
        degradedReason={data?.error}
      />

      {/* Bank Header */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1.5 max-w-2xl">
          <div className="flex items-center gap-2 text-xs font-mono text-cyan-400">
            <Brain className="h-4 w-4" /> BANK: {data?.bank_id || 'northwind-sre'} · SKEPTICISM {data?.skepticism || 4}/5
          </div>
          <h2 className="text-base font-semibold text-white">What DéjàOps Has Learned</h2>
          <p className="text-xs text-slate-300">
            <strong>Mission:</strong> {data?.mission}
          </p>
        </div>

        <button
          onClick={handleRefresh}
          disabled={refreshing}
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
          Refresh Mental Models
        </button>
      </div>

      {/* Counts */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: 'World Facts', value: counts.world ?? 0, color: 'text-sky-300' },
          { label: 'Experience Memories', value: counts.experience ?? 0, color: 'text-amber-300' },
          { label: 'Consolidated Observations', value: counts.observation ?? 0, color: 'text-emerald-300' },
          { label: 'Mental Models', value: counts.mental_models ?? 0, color: 'text-purple-300' },
        ].map((card) => (
          <div key={card.label} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-[11px] font-mono text-slate-400">{card.label}</div>
            <div className={`text-2xl font-bold mt-1 ${card.color}`}>{card.value}</div>
          </div>
        ))}
      </div>

      {/* Mental Models */}
      <div className="space-y-3">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <BookOpen className="h-4 w-4 text-purple-400" /> Hindsight Mental Models
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {(data?.mental_models || []).map((mm) => (
            <div key={mm.id || mm.name} className="rounded-xl border border-purple-500/30 bg-slate-900/80 p-5 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-purple-200">{mm.name}</h3>
                {mm.last_refreshed_at && (
                  <span className="text-[10px] font-mono text-slate-400">
                    Updated {mm.last_refreshed_at.slice(0, 16).replace('T', ' ')}
                  </span>
                )}
              </div>
              <div className="text-[11px] font-mono text-slate-400 bg-slate-950/70 border border-slate-800 rounded px-2.5 py-1.5">
                Query: {mm.source_query}
              </div>
              <div className="text-xs text-slate-200 whitespace-pre-wrap leading-relaxed max-h-80 overflow-y-auto pr-1">
                {mm.content}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Consolidated Observations + Directives */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Sparkles className="h-4 w-4 text-emerald-400" /> Consolidated Observations ({(data?.observations || []).length})
          </div>
          {(data?.observations || []).length === 0 ? (
            <div className="text-xs text-slate-400 py-6 text-center border border-dashed border-slate-800 rounded-lg">
              Hindsight is consolidating observations from retained incidents. Click Refresh Mental Models in a moment.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-96 overflow-y-auto pr-1">
              {data.observations.map((obs) => (
                <div key={obs.id} className="rounded-lg border border-emerald-500/25 bg-slate-950/70 p-3 space-y-1.5">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[10px] font-mono uppercase px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                      observation
                    </span>
                    {(obs.tags || []).slice(0, 4).map((t) => (
                      <span key={t} className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-800 text-slate-300">
                        {t}
                      </span>
                    ))}
                  </div>
                  <p className="text-xs text-slate-200 leading-relaxed">{obs.text}</p>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-4 rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <ShieldCheck className="h-4 w-4 text-cyan-400" /> Bank Directives
          </div>
          <div className="space-y-2.5">
            {(data?.directives || []).map((d) => (
              <div key={d.name} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                <div className="flex items-center gap-1.5 text-xs font-mono text-cyan-300">
                  <CheckCircle2 className="h-3.5 w-3.5" /> {d.name}
                </div>
                <p className="text-xs text-slate-300">{d.content}</p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
