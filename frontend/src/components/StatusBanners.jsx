import { AlertTriangle, Database, Loader2, WifiOff } from 'lucide-react'

export function StatusBanners({ memoryStatus, degraded, degradedReason }) {
  if (!degraded && (!memoryStatus || memoryStatus === 'online')) {
    return null
  }

  return (
    <div className="space-y-2 mb-4">
      {memoryStatus === 'updating' && (
        <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs">
          <Loader2 className="h-4 w-4 animate-spin shrink-0" />
          <span>
            <strong>Memory updating...</strong> Hindsight is consolidating newly retained incident outcomes and refreshing mental models in the background.
          </span>
        </div>
      )}
      {memoryStatus === 'cold_start' && (
        <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-lg bg-sky-500/10 border border-sky-500/30 text-sky-300 text-xs">
          <Database className="h-4 w-4 shrink-0" />
          <span>
            <strong>Cold Start:</strong> The memory bank currently has no prior matching incidents. Feedback from this incident will train future triage.
          </span>
        </div>
      )}
      {memoryStatus === 'unavailable' && (
        <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-lg bg-rose-500/10 border border-rose-500/40 text-rose-300 text-xs">
          <WifiOff className="h-4 w-4 shrink-0" />
          <span>
            <strong>Hindsight Memory Unavailable:</strong> Falling back to stateless Groq reasoning. Runbook warnings and historical citations are disabled until Hindsight reconnects.
          </span>
        </div>
      )}
      {degraded && degradedReason && (
        <div className="flex items-center gap-2.5 px-4 py-2.5 rounded-lg bg-amber-500/10 border border-amber-500/40 text-amber-200 text-xs">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            <strong>Degraded Mode Notice:</strong> {degradedReason}
          </span>
        </div>
      )}
    </div>
  )
}
