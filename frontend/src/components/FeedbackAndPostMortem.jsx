import { useState } from 'react'
import { CheckCircle2, FileCheck2, Loader2, RefreshCw, ThumbsDown, ThumbsUp, AlertCircle } from 'lucide-react'

export function FeedbackAndPostMortem({
  incident,
  runbooks = [],
  onSubmitFeedback,
  onResolve,
  onRerunComparison,
  busyAction,
}) {
  const [selectedRunbook, setSelectedRunbook] = useState(
    incident?.memory_on_briefing?.ranked_actions?.[0]?.runbook_id || 'RB-01'
  )
  const [notes, setNotes] = useState('')
  const [ttr, setTtr] = useState(14)
  const [engineer, setEngineer] = useState('Priya Nair')
  const [resolutionNotes, setResolutionNotes] = useState('')

  const handleFeedback = (outcome) => {
    const rb = runbooks.find((r) => r.runbook_id === selectedRunbook)
    onSubmitFeedback({
      outcome,
      runbook_id: selectedRunbook,
      action_taken: rb ? rb.title : selectedRunbook,
      notes:
        notes ||
        (outcome === 'failed'
          ? `${selectedRunbook} failed — symptoms returned quickly.`
          : `${selectedRunbook} resolved the incident cleanly.`),
      time_to_resolve_min: Number(ttr) || 15,
      engineer,
    })
  }

  return (
    <div className="space-y-4">
      {/* Feedback Card */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-semibold text-white">Engineer Outcome Feedback (Retained to Hindsight)</h3>
            <p className="text-xs text-slate-400">
              Mark whether the remediation worked or failed. Hindsight updates future rankings immediately.
            </p>
          </div>
          <button
            onClick={onRerunComparison}
            disabled={Boolean(busyAction)}
            className="inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-cyan-300 border border-slate-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busyAction === 'compare' ? 'animate-spin' : ''}`} />
            Re-run Briefing (Test Learning)
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
          <div>
            <label className="block text-[11px] font-mono text-slate-400 mb-1">Runbook / Action</label>
            <select
              value={selectedRunbook}
              onChange={(e) => setSelectedRunbook(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
            >
              {runbooks.map((rb) => (
                <option key={rb.runbook_id} value={rb.runbook_id}>
                  {rb.runbook_id}: {rb.title}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-mono text-slate-400 mb-1">Engineer</label>
            <input
              value={engineer}
              onChange={(e) => setEngineer(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
            />
          </div>
          <div>
            <label className="block text-[11px] font-mono text-slate-400 mb-1">Time to Resolve (min)</label>
            <input
              type="number"
              min={1}
              max={1440}
              value={ttr}
              onChange={(e) => setTtr(e.target.value)}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:border-cyan-500"
            />
          </div>
        </div>

        <textarea
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Notes (e.g. 'Rolled back checkout-api v2.43.0 and raised HikariPool maxPoolSize=50; p99 recovered in 4m')"
          className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-cyan-500 mb-3"
        />

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => handleFeedback('worked')}
            disabled={Boolean(busyAction)}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-medium disabled:opacity-50"
          >
            {busyAction === 'feedback' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ThumbsUp className="h-3.5 w-3.5" />}
            Worked
          </button>
          <button
            onClick={() => handleFeedback('partially')}
            disabled={Boolean(busyAction)}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-medium disabled:opacity-50"
          >
            <AlertCircle className="h-3.5 w-3.5" />
            Partially
          </button>
          <button
            onClick={() => handleFeedback('failed')}
            disabled={Boolean(busyAction)}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-medium disabled:opacity-50"
          >
            <ThumbsDown className="h-3.5 w-3.5" />
            Failed
          </button>
        </div>

        {incident?.feedback_history?.length > 0 && (
          <div className="mt-4 pt-3 border-t border-slate-800 space-y-1.5">
            <div className="text-[11px] font-mono text-slate-400">Recorded Feedback ({incident.feedback_history.length})</div>
            {incident.feedback_history.map((fb, idx) => (
              <div key={idx} className="text-xs bg-slate-950/70 border border-slate-800 rounded px-3 py-1.5 flex flex-wrap items-center gap-2">
                <span
                  className={`font-mono uppercase text-[10px] px-1.5 py-0.5 rounded ${
                    fb.outcome === 'worked'
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : fb.outcome === 'failed'
                      ? 'bg-rose-500/15 text-rose-300'
                      : 'bg-amber-500/15 text-amber-300'
                  }`}
                >
                  {fb.outcome}
                </span>
                <span className="font-mono text-cyan-300">{fb.runbook_id}</span>
                <span className="text-slate-300">{fb.notes}</span>
                <span className="text-slate-500 ml-auto font-mono text-[10px]">{fb.engineer} · {fb.time_to_resolve_min}m</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Resolve & Post-Mortem */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-semibold text-white">Resolve & Auto-Draft Post-Mortem</h3>
            <p className="text-xs text-slate-400">
              Scribe synthesizes timeline, root cause, fix, and prevention from Recall + Reflect, then retains it.
            </p>
          </div>
          <button
            onClick={() => onResolve({ resolution_notes: resolutionNotes, engineer })}
            disabled={Boolean(busyAction)}
            className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-medium disabled:opacity-50"
          >
            {busyAction === 'resolve' ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileCheck2 className="h-3.5 w-3.5" />}
            {incident?.post_mortem ? 'Regenerate Post-Mortem' : 'Resolve & Draft Post-Mortem'}
          </button>
        </div>

        <input
          value={resolutionNotes}
          onChange={(e) => setResolutionNotes(e.target.value)}
          placeholder="Optional final resolution summary..."
          className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-200 placeholder:text-slate-600 focus:outline-none focus:border-cyan-500"
        />

        {incident?.post_mortem && (
          <div className="mt-4 rounded-lg border border-emerald-500/30 bg-slate-950/90 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-emerald-400 text-xs font-semibold">
                <CheckCircle2 className="h-4 w-4" />
                {incident.post_mortem.title}
              </div>
              <span className="text-[10px] font-mono text-slate-400">
                Retained doc: {incident.post_mortem.retained_document_id}
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div className="bg-slate-900/70 rounded p-2.5 border border-slate-800">
                <div className="text-[10px] font-mono uppercase text-slate-400 mb-1">Root Cause</div>
                <p className="text-slate-200">{incident.post_mortem.root_cause}</p>
              </div>
              <div className="bg-slate-900/70 rounded p-2.5 border border-slate-800">
                <div className="text-[10px] font-mono uppercase text-slate-400 mb-1">Fix Applied</div>
                <p className="text-slate-200">{incident.post_mortem.fix_applied}</p>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              <div>
                <div className="text-[10px] font-mono uppercase text-slate-400 mb-1">Timeline</div>
                <ul className="list-disc list-inside space-y-1 text-slate-300">
                  {(incident.post_mortem.timeline || []).map((t, idx) => (
                    <li key={idx}>{t}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="text-[10px] font-mono uppercase text-slate-400 mb-1">Prevention Actions</div>
                <ul className="list-disc list-inside space-y-1 text-cyan-200">
                  {(incident.post_mortem.prevention_actions || []).map((p, idx) => (
                    <li key={idx}>{p}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
