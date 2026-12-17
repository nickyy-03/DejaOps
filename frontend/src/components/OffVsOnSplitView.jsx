import { useState } from 'react'
import {
  AlertOctagon,
  Brain,
  Cpu,
  GitBranch,
  ShieldAlert,
  Sparkles,
  UserCheck,
  ZapOff,
} from 'lucide-react'

function BriefingColumn({ briefing, isMemoryOn }) {
  if (!briefing) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 text-xs text-slate-400">
        No briefing available for this mode yet. Click "Re-run Briefing" to generate.
      </div>
    )
  }

  return (
    <div
      className={`rounded-xl border p-5 flex flex-col gap-4 ${
        isMemoryOn
          ? 'border-cyan-500/40 bg-gradient-to-b from-slate-900/90 to-slate-950/90 shadow-lg shadow-cyan-950/20'
          : 'border-slate-800 bg-slate-900/50'
      }`}
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-800">
        <div className="flex items-center gap-2">
          {isMemoryOn ? (
            <div className="h-7 w-7 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center text-cyan-400">
              <Brain className="h-4 w-4" />
            </div>
          ) : (
            <div className="h-7 w-7 rounded-lg bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-400">
              <ZapOff className="h-4 w-4" />
            </div>
          )}
          <div>
            <div className="text-sm font-semibold text-white">
              {isMemoryOn ? 'Memory ON · Hindsight Powered' : 'Memory OFF · Stateless Baseline'}
            </div>
            <div className="text-[11px] font-mono text-slate-400 flex items-center gap-2">
              <span className="inline-flex items-center gap-1">
                <Cpu className="h-3 w-3" /> {briefing.model_used}
              </span>
              <span>· {briefing.latency_ms}ms</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span
            className={`text-xs font-mono px-2.5 py-1 rounded-full border ${
              isMemoryOn
                ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30'
                : 'bg-slate-800 text-slate-400 border-slate-700'
            }`}
          >
            Confidence: {Math.round((briefing.confidence || 0) * 100)}%
          </span>
        </div>
      </div>

      {/* Likely Root Cause */}
      <div className="rounded-lg bg-slate-950/80 border border-slate-800 p-3.5">
        <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mb-1">
          Likely Root Cause
        </div>
        <p className="text-xs text-slate-100 leading-relaxed">{briefing.likely_root_cause}</p>
      </div>

      {/* Who fixed this + Deploy correlation (Memory ON shine) */}
      {isMemoryOn && (briefing.who_fixed_last_time || briefing.deploy_correlation) && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          {briefing.who_fixed_last_time && (
            <div className="rounded-lg bg-emerald-950/30 border border-emerald-500/30 p-3">
              <div className="flex items-center gap-1.5 text-[10px] font-mono uppercase text-emerald-300 mb-1">
                <UserCheck className="h-3.5 w-3.5" /> Who Fixed This Last Time
              </div>
              <p className="text-xs text-emerald-100">{briefing.who_fixed_last_time}</p>
            </div>
          )}
          {briefing.deploy_correlation && (
            <div className="rounded-lg bg-amber-950/30 border border-amber-500/30 p-3">
              <div className="flex items-center gap-1.5 text-[10px] font-mono uppercase text-amber-300 mb-1">
                <GitBranch className="h-3.5 w-3.5" /> Deploy Correlation
              </div>
              <p className="text-xs text-amber-100">{briefing.deploy_correlation}</p>
            </div>
          )}
        </div>
      )}

      {/* DO NOT DO Warnings */}
      {briefing.do_not_do?.length > 0 && (
        <div className="space-y-2">
          {briefing.do_not_do.map((w, idx) => (
            <div
              key={idx}
              className="rounded-lg bg-rose-950/40 border border-rose-500/50 p-3.5"
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <div className="flex items-center gap-1.5 text-xs font-bold text-rose-300">
                  <AlertOctagon className="h-4 w-4 text-rose-400 shrink-0" />
                  DO NOT DO THIS: {w.runbook_id} — {w.action}
                </div>
                {w.failure_rate_text && (
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-rose-500/20 text-rose-200 border border-rose-500/40">
                    {w.failure_rate_text}
                  </span>
                )}
              </div>
              <p className="text-xs text-rose-100/90 leading-relaxed">{w.reason}</p>
              {w.cited_incidents?.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {w.cited_incidents.map((id) => (
                    <span
                      key={id}
                      className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-rose-500/15 text-rose-200 border border-rose-500/30"
                    >
                      {id}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Ranked Actions */}
      <div>
        <div className="text-[10px] font-mono uppercase tracking-wider text-slate-400 mb-2">
          Top Ranked Actions
        </div>
        <div className="space-y-2.5">
          {(briefing.ranked_actions || []).map((act) => (
            <div
              key={act.rank}
              className={`rounded-lg border p-3 ${
                act.is_destructive
                  ? 'border-rose-500/40 bg-rose-950/20'
                  : act.rank === 1 && isMemoryOn
                  ? 'border-cyan-500/40 bg-cyan-950/20'
                  : 'border-slate-800 bg-slate-950/70'
              }`}
            >
              <div className="flex flex-wrap items-center gap-2 mb-1">
                <span className="text-[11px] font-mono font-bold px-1.5 py-0.5 rounded bg-slate-800 text-slate-200">
                  #{act.rank}
                </span>
                {act.runbook_id && (
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                    {act.runbook_id}
                  </span>
                )}
                <span className="text-xs font-semibold text-white">{act.action}</span>
                {isMemoryOn && (act.success_count > 0 || act.failure_count > 0) && (
                  <span className="ml-auto text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                    <span className="text-emerald-400">{act.success_count} worked</span>
                    {' / '}
                    <span className="text-rose-400">{act.failure_count} failed</span>
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{act.rationale}</p>
              {act.warning && (
                <div className="mt-1.5 flex items-center gap-1.5 text-[11px] text-rose-300">
                  <ShieldAlert className="h-3.5 w-3.5 shrink-0" /> {act.warning}
                </div>
              )}
              {act.cited_incidents?.length > 0 && (
                <div className="mt-2 flex flex-wrap items-center gap-1.5">
                  <span className="text-[10px] text-slate-500 font-mono">Evidence:</span>
                  {act.cited_incidents.map((id) => (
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
      </div>

      {!isMemoryOn && (
        <div className="text-[11px] text-slate-500 italic pt-1 border-t border-slate-800/80">
          Stateless mode: 0 Hindsight memories recalled, 0 past incident citations, unaware of RB-12 failures.
        </div>
      )}
    </div>
  )
}

export function OffVsOnSplitView({ memoryOff, memoryOn }) {
  const [viewMode, setViewMode] = useState('split') // 'split' | 'on' | 'off'

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold text-white">
            Memory OFF vs ON Comparison <span className="text-xs font-normal text-slate-400">(Same alert · Same Groq LLM)</span>
          </h2>
        </div>
        <div className="inline-flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
          {[
            { id: 'split', label: 'Split View (OFF vs ON)' },
            { id: 'on', label: 'Memory ON' },
            { id: 'off', label: 'Memory OFF' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setViewMode(tab.id)}
              className={`px-3 py-1 rounded-md transition-colors ${
                viewMode === tab.id
                  ? 'bg-cyan-600 text-white font-medium'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {viewMode === 'split' && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <BriefingColumn briefing={memoryOff} isMemoryOn={false} />
          <BriefingColumn briefing={memoryOn} isMemoryOn={true} />
        </div>
      )}
      {viewMode === 'on' && <BriefingColumn briefing={memoryOn} isMemoryOn={true} />}
      {viewMode === 'off' && <BriefingColumn briefing={memoryOff} isMemoryOn={false} />}
    </div>
  )
}
