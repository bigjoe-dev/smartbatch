import { useNavigate } from 'react-router-dom'
import { Settings, Trash2, Target, Utensils, ChevronRight, Brain } from 'lucide-react'
import PageHeader from '../components/layout/PageHeader'
import TodayOverview from '../components/dashboard/TodayOverview'
import AlertBanner from '../components/dashboard/AlertBanner'
import MenuConfigurator from '../components/dashboard/MenuConfigurator'
import DishCard from '../components/shared/DishCard'
import MetricCard from '../components/shared/MetricCard'
import LoadingSkeleton from '../components/shared/LoadingSkeleton'
import PullRefreshIndicator from '../components/shared/PullRefreshIndicator'
import { useStore } from '../store/useStore'
import { useSimulatedLoading } from '../hooks/useSimulatedLoading'
import { usePullToRefresh } from '../hooks/usePullToRefresh'
import type { PrepStatus } from '../types'

function useDishPrepStatus(dishId: string): { prepStatus: PrepStatus; doneTrays: number; totalTrays: number } {
  const batches = useStore((s) => s.batches)
  const dishBatches = batches.filter((b) => b.dishId === dishId && !b.isBackup)
  const doneTrays = dishBatches.filter((b) => b.status === 'done').length
  const totalTrays = dishBatches.length
  const hasInProgress = dishBatches.some((b) => b.status === 'in-progress')

  let prepStatus: PrepStatus = 'not-started'
  if (doneTrays === totalTrays && totalTrays > 0) {
    prepStatus = 'ready'
  } else if (doneTrays > 0 || hasInProgress) {
    prepStatus = 'in-prep'
  }

  return { prepStatus, doneTrays, totalTrays }
}

function DishCardWithStatus({ dishId, onTap }: { dishId: string; onTap: () => void }) {
  const dishes = useStore((s) => s.dishes)
  const dish = dishes.find((d) => d.id === dishId)
  const forecasts = useStore((s) => s.forecasts)
  const forecast = forecasts.find((f) => f.dishId === dishId)
  const { prepStatus, doneTrays, totalTrays } = useDishPrepStatus(dishId)

  if (!dish || !forecast) return null

  return (
    <DishCard
      name={dish.name}
      line={dish.line}
      trayCount={doneTrays}
      totalTrays={totalTrays}
      confidence={forecast.confidence}
      confidenceLevel={forecast.confidenceLevel}
      prepStatus={prepStatus}
      onTap={onTap}
    />
  )
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const { loading, reload } = useSimulatedLoading()
  const { pulling, pullDistance, refreshing } = usePullToRefresh(reload)

  const forecasts = useStore((s) => s.forecasts)
  const dishes = useStore((s) => s.dishes)
  const wasteSummary = useStore((s) => s.wasteSummary)
  const impact = useStore((s) => s.impact)
  const mlStatus = useStore((s) => s.mlStatus)
  const menuConfigured = useStore((s) => s.menuConfigured)

  const lowConfidenceAlerts = forecasts
    .filter((f) => f.confidence < 70)
    .map((f) => ({
      dish: dishes.find((d) => d.id === f.dishId)?.name ?? f.dishId,
      forecast: f,
    }))

  const yesterdayWaste = wasteSummary.find((w) => w.date === '2026-03-18')
  const yesterdayWasteKg = yesterdayWaste?.totalKg ?? 0

  return (
    <div>
      <PullRefreshIndicator pulling={pulling} pullDistance={pullDistance} refreshing={refreshing} />
      <PageHeader
        title="Good Morning"
        subtitle="TU Munich Mensa Garching"
        actions={
          <button
            onClick={() => navigate('/settings')}
            className="w-12 h-12 flex items-center justify-center rounded-xl tap-feedback text-neutral-900/40 hover:text-neutral-900/60"
            aria-label="Settings"
          >
            <Settings size={22} />
          </button>
        }
      />

      <div className="p-4 space-y-5">
        {loading ? (
          <>
            <LoadingSkeleton variant="text" count={1} />
            <LoadingSkeleton variant="card" count={5} />
            <LoadingSkeleton variant="metric" count={3} />
          </>
        ) : (
          <div className="stagger-container space-y-5">
            {/* Date, weather, event note */}
            <TodayOverview />

            {/* Low confidence alert */}
            <AlertBanner
              alerts={lowConfidenceAlerts}
              onTap={() => navigate('/forecast')}
            />

            {/* ML Menu Configurator — shows when model is trained */}
            {mlStatus?.model_trained && (
              <MenuConfigurator onConfigured={() => reload()} />
            )}

            {/* ML active indicator */}
            {mlStatus?.model_trained && menuConfigured && dishes.length > 0 && (
              <div className="flex items-center gap-2 px-3 py-2 bg-primary/5 rounded-xl">
                <Brain size={16} className="text-primary" />
                <span className="text-xs font-medium text-primary">
                  ML predictions active — {dishes.length} dishes configured
                </span>
              </div>
            )}

            {/* Today's dishes */}
            <section>
              <div className="flex items-center justify-between mb-3">
                <h2 className="text-base font-bold text-neutral-900">
                  Today's Dishes
                </h2>
                <button
                  onClick={() => navigate('/forecast')}
                  className="flex items-center gap-1 text-sm font-semibold text-primary tap-feedback"
                >
                  View Forecast
                  <ChevronRight size={16} />
                </button>
              </div>
              <div className="space-y-3">
                {dishes.map((dish) => (
                  <DishCardWithStatus
                    key={dish.id}
                    dishId={dish.id}
                    onTap={() => navigate('/forecast')}
                  />
                ))}
              </div>
            </section>

            {/* Quick stats */}
            <section>
              <h2 className="text-base font-bold text-neutral-900 mb-3">
                At a Glance
              </h2>
              <div className="grid grid-cols-3 gap-3">
                <MetricCard
                  icon={<Trash2 size={16} />}
                  label="Yesterday's Waste"
                  value={`${yesterdayWasteKg} kg`}
                  trend={{ value: '-15%', positive: true }}
                />
                <MetricCard
                  icon={<Target size={16} />}
                  label="Forecast Accuracy"
                  value={`${impact.forecastAccuracy}%`}
                />
                <MetricCard
                  icon={<Utensils size={16} />}
                  label="Redirected"
                  value={`${impact.mealsRedirected}`}
                  trend={{ value: '+12', positive: true }}
                />
              </div>
            </section>
          </div>
        )}
      </div>
    </div>
  )
}
