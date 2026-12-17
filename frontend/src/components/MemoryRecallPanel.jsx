import { Brain, Calendar, FileText, Sparkles } from 'lucide-react'

const TYPE_STYLES = {
  world: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  experience: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  observation: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
}

export function MemoryRecallPanel({ memories = [], reflectSummary }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <Brain className="h-4 w-4 text-cyan-400" />
          <h3 className="text-sm font-semibold text-white">Hindsight Memory Recall</h3>
        </div>
        <span className="text-xs font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
          {memories.length} retrieved
        </span>
      </div>

      {reflectSummary && (
        <div className="mb-4 rounded-lg border border-indigo-500/30 bg-indigo-950/30 p-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-indigo-300 mb-1.5">
            <Sparkles className="h-3.5 w-3.5" /> Hindsight Reflect Synthesis (Skepticism 4/5 · Directives Enforced)
          </div>
          <p className="text-xs text-slate-200 whitespace-pre-wrap leading-relaxed">{reflectSummary}</p>
        </div>
      )}

      {memories.length === 0 ? (
        <div className="text-xs text-slate-400 py-6 text-center border border-dashed border-slate-800 rounded-lg">
          No Hindsight memories retrieved for this view.
        </div>
      ) : (
        <div className="space-y-2.5 max-h-[520px] overflow-y-auto pr-1">
          {memories.map((m, i) => {
            const badgeClass = TYPE_STYLES[m.memory_type] || TYPE_STYLES.world
            return (
              <div
                key={m.id || i}
                className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 hover:border-slate-700 transition-colors"
              >
                <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                  <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded border ${badgeClass}`}>
                    {m.memory_type}
                  </span>
                  {m.source_incident_id && (
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                      {m.source_incident_id}
                    </span>
                  )}
                  {m.date && (
                    <span className="inline-flex items-center gap-1 text-[10px] font-mono text-slate-400">
                      <Calendar className="h-3 w-3" /> {m.date}
                    </span>
                  )}
                  {m.retrieval_pass && (
                    <span className="text-[10px] font-mono text-slate-500 ml-auto">
                      pass:{m.retrieval_pass}
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{m.text}</p>
                {m.document_id && (
                  <div className="mt-1.5 flex items-center gap-1 text-[10px] font-mono text-slate-500">
                    <FileText className="h-3 w-3" /> doc:{m.document_id}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
