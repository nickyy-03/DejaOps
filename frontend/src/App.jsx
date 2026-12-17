import { useEffect, useState } from 'react'
import {
  Activity,
  Brain,
  CheckCircle2,
  Layers,
  ShieldAlert,
  TrendingUp,
  AlertTriangle,
} from 'lucide-react'
import { api } from './api/client'
import { DemoModeBar } from './components/DemoModeBar'
import { IncidentFeedPage } from './pages/IncidentFeedPage'
import { AlertDetailPage } from './pages/AlertDetailPage'
import { LearningCurvePage } from './pages/LearningCurvePage'
import { LearnedMemoryPage } from './pages/LearnedMemoryPage'

export default function App() {
  const [page, setPage] = useState('feed') // 'feed' | 'detail' | 'curve' | 'learned'
  const [health, setHealth] = useState(null)
  const [overview, setOverview] = useState(null)
  const [selectedIncident, setSelectedIncident] = useState(null)
  const [loadingOverview, setLoadingOverview] = useState(true)
  const [busyAction, setBusyAction] = useState(null) // 'simulate' | 'feedback' | 'resolve' | 'compare' | null
  const [memoryUpdatingBanner, setMemoryUpdatingBanner] = useState(false)
  const [toastError, setToastError] = useState(null)

  // 60s Demo Mode state
  const [demoActive, setDemoActive] = useState(false)
  const [demoStep, setDemoStep] = useState(1)

  const refreshOverview = async () => {
    setLoadingOverview(true)
    try {
      const data = await api.getOverview()
      setOverview(data)
    } catch (err) {
      setToastError(err.message)
    } finally {
      setLoadingOverview(false)
    }
  }

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => {})
    refreshOverview()
  }, [])

  const updateIncidentState = (updated) => {
    setSelectedIncident(updated)
    setOverview((prev) => {
      if (!prev) return prev
      const existing = prev.active_incidents || []
      const exists = existing.some((i) => i.incident_id === updated.incident_id)
      const nextActive = exists
        ? existing.map((i) => (i.incident_id === updated.incident_id ? updated : i))
        : [updated, ...existing]
      return { ...prev, active_incidents: nextActive }
    })
  }

  const handleSimulateHero = async () => {
    setBusyAction('simulate')
    setToastError(null)
    try {
      const res = await api.simulateAlert({ hero: true })
      updateIncidentState(res.incident)
      setPage('detail')
      return res.incident
    } catch (err) {
      setToastError(err.message)
      return null
    } finally {
      setBusyAction(null)
    }
  }

  const handleSimulateAlert = async (alertNumber) => {
    setBusyAction('simulate')
    setToastError(null)
    try {
      const res = await api.simulateAlert({ alertNumber })
      updateIncidentState(res.incident)
      setPage('detail')
    } catch (err) {
      setToastError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const handleIngestCustom = async (payload) => {
    setBusyAction('simulate')
    setToastError(null)
    try {
      const res = await api.ingestAlert(payload)
      updateIncidentState(res.incident)
      setPage('detail')
    } catch (err) {
      setToastError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  const handleSubmitFeedback = async (incidentId, payload) => {
    setBusyAction('feedback')
    setToastError(null)
    setMemoryUpdatingBanner(true)
    try {
      const res = await api.submitFeedback(incidentId, payload)
      updateIncidentState(res.incident)
      setTimeout(() => setMemoryUpdatingBanner(false), 3500)
      return res.incident
    } catch (err) {
      setToastError(err.message)
      setMemoryUpdatingBanner(false)
      return null
    } finally {
      setBusyAction(null)
    }
  }

  const handleResolve = async (incidentId, payload) => {
    setBusyAction('resolve')
    setToastError(null)
    try {
      const res = await api.resolveIncident(incidentId, payload)
      updateIncidentState(res.incident)
      return res.incident
    } catch (err) {
      setToastError(err.message)
      return null
    } finally {
      setBusyAction(null)
    }
  }

  const handleRerunComparison = async (incidentId) => {
    setBusyAction('compare')
    setToastError(null)
    try {
      const res = await api.rerunComparison(incidentId)
      updateIncidentState(res.incident)
    } catch (err) {
      setToastError(err.message)
    } finally {
      setBusyAction(null)
    }
  }

  // Demo Mode orchestration
  const handleStartDemo = async () => {
    setDemoActive(true)
    setDemoStep(1)
    const inc = await handleSimulateHero()
    if (inc) setDemoStep(2)
  }

  const handleAdvanceDemo = async () => {
    if (demoStep === 1) {
      const inc = await handleSimulateHero()
      if (inc) setDemoStep(2)
    } else if (demoStep === 2) {
      setPage('detail')
      setDemoStep(3)
    } else if (demoStep === 3 && selectedIncident) {
      await handleSubmitFeedback(selectedIncident.incident_id, {
        outcome: 'worked',
        runbook_id: 'RB-01',
        action_taken: 'Rollback Latest Service Deploy & Tune Hikari/Postgres Pool',
        notes: 'Rolled back checkout-api v2.43.0 and raised HikariPool ceiling; avoided RB-12 trap. Recovered in 14m.',
        time_to_resolve_min: 14,
        engineer: 'Priya Nair',
      })
      setDemoStep(4)
    } else if (demoStep === 4 && selectedIncident) {
      await handleResolve(selectedIncident.incident_id, {
        resolution_notes: 'Rolled back Friday deploy v2.43.0 via ArgoCD and raised HikariPool maxPoolSize=50.',
        engineer: 'Priya Nair',
      })
      setDemoStep(5)
    } else if (demoStep === 5) {
      setPage('curve')
    }
  }

  const navItems = [
    { id: 'feed', label: 'Incident Feed', icon: Activity },
    { id: 'detail', label: 'OFF vs ON Triage', icon: Layers, disabled: !selectedIncident },
    { id: 'curve', label: 'Learning Curve', icon: TrendingUp },
    { id: 'learned', label: 'What Agent Learned', icon: Brain },
  ]

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="border-b border-slate-800 bg-slate-900/90 backdrop-blur px-6 py-3">
        <div className="max-w-7xl mx-auto flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3 cursor-pointer" onClick={() => setPage('feed')}>
            <div className="h-9 w-9 rounded-lg bg-cyan-500/15 border border-cyan-500/40 flex items-center justify-center text-cyan-400">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-white">DéjàOps</h1>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 border border-cyan-500/30">
                  NORTHWIND PAY SRE
                </span>
              </div>
              <p className="text-[11px] text-slate-400">On-call agent with persistent Hindsight memory</p>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5">
            {navItems.map((item) => {
              const Icon = item.icon
              const active = page === item.id
              return (
                <button
                  key={item.id}
                  disabled={item.disabled}
                  onClick={() => setPage(item.id)}
                  className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                    active
                      ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/40'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/70 disabled:opacity-40 disabled:cursor-not-allowed'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </button>
              )
            })}
          </nav>

          <div className="flex items-center gap-3">
            {health?.hindsight?.configured ? (
              <span className="hidden sm:inline-flex items-center gap-1 text-[11px] font-mono px-2.5 py-1 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/30">
                <CheckCircle2 className="h-3 w-3" /> Hindsight: {health.hindsight.bank_id}
              </span>
            ) : null}
            <DemoModeBar
              active={demoActive}
              step={demoStep}
              busy={Boolean(busyAction)}
              onStart={handleStartDemo}
              onAdvance={handleAdvanceDemo}
              onReset={() => {
                setDemoStep(1)
                setPage('feed')
              }}
              onClose={() => setDemoActive(false)}
            />
          </div>
        </div>
      </header>

      {toastError && (
        <div className="bg-rose-950/90 border-b border-rose-500/40 px-6 py-2.5 text-xs text-rose-200">
          <div className="max-w-7xl mx-auto flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-rose-400" /> {toastError}
            </span>
            <button onClick={() => setToastError(null)} className="text-rose-300 hover:text-white font-mono">
              dismiss
            </button>
          </div>
        </div>
      )}

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-6">
        {page === 'feed' && (
          <IncidentFeedPage
            overview={overview}
            loading={loadingOverview}
            busySimulate={busyAction === 'simulate'}
            onSimulateHero={handleSimulateHero}
            onSimulateAlert={handleSimulateAlert}
            onIngestCustom={handleIngestCustom}
            onOpenIncident={(inc) => {
              setSelectedIncident(inc)
              setPage('detail')
            }}
          />
        )}

        {page === 'detail' && (
          <AlertDetailPage
            incident={selectedIncident}
            runbooks={overview?.runbooks || []}
            memoryUpdatingBanner={memoryUpdatingBanner}
            busyAction={busyAction}
            onBack={() => setPage('feed')}
            onSubmitFeedback={handleSubmitFeedback}
            onResolve={handleResolve}
            onRerunComparison={handleRerunComparison}
          />
        )}

        {page === 'curve' && <LearningCurvePage />}

        {page === 'learned' && <LearnedMemoryPage />}
      </main>
    </div>
  )
}
