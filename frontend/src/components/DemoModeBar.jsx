import { ChevronRight, Loader2, Play, RotateCcw, Sparkles, X } from 'lucide-react'

const STEPS = [
  {
    step: 1,
    title: '1. Hero Alert Fires',
    caption: 'Simulate "checkout-api p99 latency > 4s, HikariPool-1 - Connection is not available" and compare Memory OFF vs ON.',
    cta: 'Fire Hero Alert',
  },
  {
    step: 2,
    title: '2. Spot the RB-12 Trap',
    caption: 'Left (Memory OFF) gives generic DB restart advice. Right (Memory ON) cites INC-2210, INC-2284, INC-2398, warns DO NOT run RB-12, and ranks RB-01 #1.',
    cta: 'Inspect Memory Recall',
  },
  {
    step: 3,
    title: '3. Record Engineer Outcome',
    caption: 'Mark RB-01 as WORKED (14m) to retain a new experience memory into Hindsight and trigger mental model refresh.',
    cta: 'Retain Worked Outcome',
  },
  {
    step: 4,
    title: '4. Auto-Draft Post-Mortem',
    caption: 'Resolve the incident and let Scribe auto-draft & retain the structured post-mortem from Hindsight Recall + Reflect.',
    cta: 'Draft Post-Mortem',
  },
  {
    step: 5,
    title: '5. View Learning Curve & Learned Brain',
    caption: 'Replay Alerts #1, #5, #20 to show confidence & memory growth, then inspect consolidated Mental Models.',
    cta: 'Open Learning Curve',
  },
]

export function DemoModeBar({
  active,
  step,
  busy,
  onStart,
  onAdvance,
  onReset,
  onClose,
}) {
  if (!active) {
    return (
      <button
        onClick={onStart}
        disabled={busy}
        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white text-xs font-semibold shadow-md shadow-cyan-900/30 disabled:opacity-50"
      >
        <Play className="h-3.5 w-3.5 fill-current" />
        Demo Mode (60s Story)
      </button>
    )
  }

  const current = STEPS.find((s) => s.step === step) || STEPS[0]

  return (
    <div className="bg-gradient-to-r from-cyan-950/90 via-slate-900 to-indigo-950/90 border-b border-cyan-500/40 px-6 py-3">
      <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 text-[11px] font-mono">
            <Sparkles className="h-3 w-3" /> DEMO STEP {current.step}/5
          </span>
          <div>
            <div className="text-xs font-semibold text-white">{current.title}</div>
            <div className="text-xs text-slate-300">{current.caption}</div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={onAdvance}
            disabled={busy}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 text-xs font-bold disabled:opacity-50"
          >
            {busy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ChevronRight className="h-3.5 w-3.5" />}
            {busy ? 'Running...' : current.cta}
          </button>
          <button
            onClick={onReset}
            disabled={busy}
            title="Restart Demo"
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
          >
            <RotateCcw className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={onClose}
            title="Exit Demo Mode"
            className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  )
}
