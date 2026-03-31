import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Trash2,
  Database,
  Brain,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Upload,
  BarChart3,
  Loader2,
} from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import { api } from '../api/client'
import type { AdminInfo, TrainMetrics } from '../api/client'

export default function AdminPage() {
  const navigate = useNavigate()
  const [info, setInfo] = useState<AdminInfo | null>(null)
  const [loading, setLoading] = useState(true)
  const [resetting, setResetting] = useState(false)
  const [showConfirm, setShowConfirm] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const fetchInfo = useCallback(async () => {
    try {
      const data = await api.getAdminInfo()
      setInfo(data)
    } catch {
      setInfo(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchInfo()
  }, [fetchInfo])

  const handleReset = async () => {
    setResetting(true)
    setMessage(null)
    try {
      const result = await api.resetDemo()
      setMessage({ type: 'success', text: result.message })
      setShowConfirm(false)
      await fetchInfo()
    } catch (e: unknown) {
      setMessage({
        type: 'error',
        text: e instanceof Error ? e.message : 'Reset failed',
      })
    } finally {
      setResetting(false)
    }
  }

  return (
    <div className="min-h-screen bg-neutral-100">
      <div className="bg-surface border-b border-neutral-900/5">
        <PageHeader
          title="Admin"
          actions={
            <button
              onClick={() => navigate(-1)}
              className="w-12 h-12 flex items-center justify-center rounded-xl tap-feedback text-neutral-900/40"
              aria-label="Back"
            >
              <ArrowLeft size={22} />
            </button>
          }
        />
      </div>

      <div className="p-4 max-w-lg mx-auto space-y-4">
        {message && (
          <div
            className={`p-3 rounded-xl text-sm flex items-center gap-2 ${
              message.type === 'success'
                ? 'bg-success/10 text-success'
                : 'bg-danger/10 text-danger'
            }`}
          >
            {message.type === 'success' ? (
              <CheckCircle2 size={16} />
            ) : (
              <AlertTriangle size={16} />
            )}
            {message.text}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 size={24} className="animate-spin text-neutral-900/30" />
          </div>
        ) : (
          <>
            {/* System status */}
            <div className="bg-surface rounded-2xl p-4 border border-neutral-900/5">
              <h2 className="text-sm font-semibold text-neutral-900 mb-3 flex items-center gap-2">
                <Database size={16} />
                System Status
              </h2>
              <div className="space-y-2">
                <StatusRow
                  label="Setup Step"
                  value={info?.setup_step || 'none'}
                  badge
                />
                <StatusRow
                  label="Training Data"
                  value={
                    info?.training_data_rows
                      ? `${info.training_data_rows.toLocaleString()} rows`
                      : 'No data'
                  }
                />
                <StatusRow
                  label="ML Model"
                  value={info?.model_trained ? 'Trained' : 'Not trained'}
                  ok={info?.model_trained}
                />
              </div>
            </div>

            {/* Model metrics */}
            {info?.model_metrics && (
              <div className="bg-surface rounded-2xl p-4 border border-neutral-900/5">
                <h2 className="text-sm font-semibold text-neutral-900 mb-3 flex items-center gap-2">
                  <BarChart3 size={16} />
                  Model Metrics
                </h2>
                <MetricsGrid metrics={info.model_metrics} />
              </div>
            )}

            {/* Actions */}
            <div className="bg-surface rounded-2xl p-4 border border-neutral-900/5 space-y-3">
              <h2 className="text-sm font-semibold text-neutral-900 flex items-center gap-2">
                <RefreshCw size={16} />
                Actions
              </h2>

              <button
                onClick={() => navigate('/setup')}
                className="w-full h-11 bg-primary/10 text-primary font-medium rounded-xl text-sm flex items-center justify-center gap-2 tap-feedback hover:bg-primary/20 transition-colors"
              >
                <Upload size={16} />
                Upload New Data / Re-train
              </button>

              {!showConfirm ? (
                <button
                  onClick={() => setShowConfirm(true)}
                  className="w-full h-11 bg-danger/10 text-danger font-medium rounded-xl text-sm flex items-center justify-center gap-2 tap-feedback hover:bg-danger/20 transition-colors"
                >
                  <Trash2 size={16} />
                  Reset Demo
                </button>
              ) : (
                <div className="border border-danger/20 rounded-xl p-4 space-y-3">
                  <div className="flex items-start gap-2">
                    <AlertTriangle size={18} className="text-danger mt-0.5" />
                    <div>
                      <p className="text-sm font-semibold text-danger">Are you sure?</p>
                      <p className="text-xs text-neutral-900/50 mt-0.5">
                        This will delete all training data, the ML model, and predictions.
                      </p>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <button
                      onClick={() => setShowConfirm(false)}
                      className="flex-1 h-10 bg-neutral-900/5 text-neutral-900/70 font-medium rounded-xl text-sm tap-feedback hover:bg-neutral-900/10 transition-colors"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={handleReset}
                      disabled={resetting}
                      className="flex-1 h-10 bg-danger text-white font-medium rounded-xl text-sm flex items-center justify-center gap-2 tap-feedback hover:bg-danger/90 transition-colors disabled:opacity-50"
                    >
                      {resetting ? (
                        <>
                          <Loader2 size={14} className="animate-spin" />
                          Resetting…
                        </>
                      ) : (
                        <>
                          <Trash2 size={14} />
                          Confirm Reset
                        </>
                      )}
                    </button>
                  </div>
                </div>
              )}
            </div>

            {/* Quick nav */}
            <div className="bg-surface rounded-2xl p-4 border border-neutral-900/5">
              <h2 className="text-sm font-semibold text-neutral-900 mb-3 flex items-center gap-2">
                <Brain size={16} />
                Quick Links
              </h2>
              <div className="grid grid-cols-2 gap-2">
                <NavButton label="Setup Wizard" to="/setup" navigate={navigate} />
                <NavButton label="Dashboard" to="/dashboard" navigate={navigate} />
                <NavButton label="Forecasts" to="/forecast" navigate={navigate} />
                <NavButton label="Settings" to="/settings" navigate={navigate} />
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  )
}

// ── Small components ────────────────────────────

function StatusRow({
  label,
  value,
  ok,
  badge,
}: {
  label: string
  value: string
  ok?: boolean
  badge?: boolean
}) {
  return (
    <div className="flex items-center justify-between text-sm">
      <span className="text-neutral-900/50">{label}</span>
      {badge ? (
        <span className="px-2 py-0.5 bg-primary/10 text-primary text-xs font-medium rounded-full">
          {value}
        </span>
      ) : ok !== undefined ? (
        <span
          className={`flex items-center gap-1 text-xs font-medium ${
            ok ? 'text-success' : 'text-neutral-900/40'
          }`}
        >
          {ok ? <CheckCircle2 size={12} /> : null}
          {value}
        </span>
      ) : (
        <span className="text-neutral-900 font-medium text-xs">{value}</span>
      )}
    </div>
  )
}

function MetricsGrid({ metrics }: { metrics: TrainMetrics }) {
  return (
    <div className="grid grid-cols-3 gap-2">
      {[
        { label: 'MAE', value: metrics.mae.toFixed(2) },
        { label: 'RMSE', value: metrics.rmse.toFixed(2) },
        { label: 'R²', value: metrics.r2.toFixed(4) },
      ].map((m) => (
        <div
          key={m.label}
          className="bg-neutral-900/[.03] rounded-xl p-2.5 text-center"
        >
          <p className="text-base font-bold text-neutral-900 tabular-nums">
            {m.value}
          </p>
          <p className="text-[10px] text-neutral-900/50 mt-0.5">{m.label}</p>
        </div>
      ))}
    </div>
  )
}

function NavButton({
  label,
  to,
  navigate,
}: {
  label: string
  to: string
  navigate: (to: string) => void
}) {
  return (
    <button
      onClick={() => navigate(to)}
      className="h-10 bg-neutral-900/[.03] text-neutral-900/70 font-medium rounded-xl text-xs tap-feedback hover:bg-neutral-900/[.06] transition-colors"
    >
      {label}
    </button>
  )
}
