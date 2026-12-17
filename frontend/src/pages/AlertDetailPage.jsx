import { ArrowLeft, Terminal } from 'lucide-react'
import { StatusBanners } from '../components/StatusBanners'
import { OffVsOnSplitView } from '../components/OffVsOnSplitView'
import { MemoryRecallPanel } from '../components/MemoryRecallPanel'
import { FeedbackAndPostMortem } from '../components/FeedbackAndPostMortem'

export function AlertDetailPage({
  incident,
  runbooks,
  memoryUpdatingBanner,
  busyAction,
  onBack,
  onSubmitFeedback,
  onResolve,
  onRerunComparison,
}) {
  if (!incident) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-8 text-center text-xs text-slate-400">
        Select an alert from the Incident Feed or simulate the Hero Alert to inspect the Memory OFF vs ON briefing.
      </div>
    )
  }

  const onBriefing = incident.memory_on_briefing
  const memStatus = memoryUpdatingBanner ? 'updating' : onBriefing?.memory_status

  return (
    <div className="space-y-5">
      {/* Header / Telemetry strip */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <button
            onClick={onBack}
            className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-white"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Incident Feed
          </button>
          <div className="flex items-center gap-2 text-[11px] font-mono">
            <span className="px-2 py-0.5 rounded bg-rose-500/15 text-rose-300 border border-rose-500/30">
              {incident.severity}
            </span>
            <span className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300">{incident.service}</span>
            <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{incident.incident_id}</span>
          </div>
        </div>

        <h2 className="text-lg font-semibold text-white mb-2">{incident.title}</h2>
        <div className="text-xs text-slate-300 mb-3">{incident.alert_text}</div>

        {incident.error_logs && (
          <div className="rounded-lg bg-slate-950 border border-slate-800 p-3">
            <div className="flex items-center gap-1.5 text-[10px] font-mono uppercase text-slate-400 mb-1.5">
              <Terminal className="h-3.5 w-3.5 text-cyan-400" /> Telemetry & Stack Trace
            </div>
            <pre className="text-[11px] font-mono text-rose-200/90 whitespace-pre-wrap overflow-x-auto">
              {incident.error_logs}
            </pre>
          </div>
        )}
      </div>

      <StatusBanners
        memoryStatus={memStatus}
        degraded={onBriefing?.degraded}
        degradedReason={onBriefing?.degraded_reason}
      />

      {/* HERO SPLIT VIEW */}
      <OffVsOnSplitView
        memoryOff={incident.memory_off_briefing}
        memoryOn={incident.memory_on_briefing}
      />

      {/* Memory Recall Panel + Feedback & Post-Mortem */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-5">
          <MemoryRecallPanel
            memories={onBriefing?.recalled_memories || []}
            reflectSummary={onBriefing?.reflect_summary}
          />
        </div>
        <div className="lg:col-span-7">
          <FeedbackAndPostMortem
            incident={incident}
            runbooks={runbooks}
            busyAction={busyAction}
            onSubmitFeedback={(payload) => onSubmitFeedback(incident.incident_id, payload)}
            onResolve={(payload) => onResolve(incident.incident_id, payload)}
            onRerunComparison={() => onRerunComparison(incident.incident_id)}
          />
        </div>
      </div>
    </div>
  )
}
