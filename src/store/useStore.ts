import { create } from 'zustand'
import type {
  User,
  Batch,
  PrepItem,
  WasteEntry,
  CookPlanAdjustment,
  DishForecast,
  Dish,
  DailyWasteSummary,
  ImpactMetrics,
  WeeklyImpact,
  RedirectItem,
  BatchStatus,
  WasteReason,
} from '../types'
import { api } from '../api/client'
import type { AvailableMenuItems, MenuConfigRequest, MlStatus } from '../api/client'

// Fallback static data — used until the very first API call resolves
import { TODAY_COOK_PLAN } from '../data/cookPlans'
import { PREP_ITEMS } from '../data/prepList'
import { WASTE_ENTRIES } from '../data/wasteLog'
import { FORECASTS } from '../data/forecasts'
import { DISHES } from '../data/dishes'
import { WEEKLY_WASTE_SUMMARY } from '../data/wasteLog'
import { CURRENT_MONTH_IMPACT, WEEKLY_IMPACT, REDIRECT_ITEMS } from '../data/impact'

interface AppState {
  // Auth
  user: User | null
  isLoggedIn: boolean
  login: (user: User) => void
  logout: () => void

  // ML / Menu state
  mlStatus: MlStatus | null
  menuConfigured: boolean
  availableMenuItems: AvailableMenuItems | null
  fetchMlStatus: () => Promise<void>
  fetchAvailableMenuItems: () => Promise<void>
  configureMenu: (config: MenuConfigRequest) => Promise<void>

  // Dishes (reference data)
  dishes: Dish[]
  fetchDishes: () => Promise<void>

  // Forecasts
  forecasts: DishForecast[]
  fetchForecasts: (date?: string) => Promise<void>

  // Cook Plan
  batches: Batch[]
  adjustments: CookPlanAdjustment[]
  fetchCookPlan: (date?: string) => Promise<void>
  updateBatchStatus: (batchId: string, status: BatchStatus) => void
  adjustTrays: (dishId: string, newTotal: number, reason: string) => void

  // Prep List
  prepItems: PrepItem[]
  fetchPrepItems: (date?: string) => Promise<void>
  togglePrepItem: (itemId: string) => void

  // Waste
  wasteEntries: WasteEntry[]
  wasteSummary: DailyWasteSummary[]
  fetchWaste: () => Promise<void>
  fetchWasteSummary: () => Promise<void>
  addWasteEntry: (dishId: string, kg: number, reason: WasteReason) => void
  removeWasteEntry: (entryId: string) => void

  // Impact
  impact: ImpactMetrics
  weeklyImpact: WeeklyImpact[]
  redirectItems: RedirectItem[]
  fetchImpact: () => Promise<void>
  fetchWeeklyImpact: () => Promise<void>
  fetchRedirects: () => Promise<void>

  // Current date for the app
  currentDate: string

  // Loading / error
  apiReady: boolean
  apiError: string | null
  initFromApi: () => Promise<void>
}

export const useStore = create<AppState>((set, get) => ({
  // Auth
  user: null,
  isLoggedIn: false,
  login: (user) => set({ user, isLoggedIn: true }),
  logout: () => set({ user: null, isLoggedIn: false }),

  // ML / Menu state
  mlStatus: null,
  menuConfigured: false,
  availableMenuItems: null,
  fetchMlStatus: async () => {
    try {
      const mlStatus = await api.getMlStatus()
      set({ mlStatus })
    } catch { /* ignore */ }
  },
  fetchAvailableMenuItems: async () => {
    try {
      const availableMenuItems = await api.getAvailableMenuItems()
      set({ availableMenuItems })
    } catch { /* ignore */ }
  },
  configureMenu: async (config) => {
    await api.configureMenu(config)
    set({ menuConfigured: true })
    // Reload dishes, forecasts, cook plan from ML-backed services
    const state = get()
    await Promise.all([
      state.fetchDishes(),
      state.fetchForecasts(),
      state.fetchCookPlan(),
    ])
  },

  // Dishes
  dishes: DISHES,
  fetchDishes: async () => {
    try {
      const dishes = await api.getDishes()
      set({ dishes })
    } catch { /* keep fallback */ }
  },

  // Forecasts
  forecasts: FORECASTS,
  fetchForecasts: async (date) => {
    try {
      const forecasts = await api.getForecasts(date)
      set({ forecasts })
    } catch { /* keep fallback */ }
  },

  // Cook Plan
  batches: TODAY_COOK_PLAN.batches,
  adjustments: TODAY_COOK_PLAN.adjustments,
  fetchCookPlan: async (date) => {
    try {
      const plan = await api.getCookPlan(date)
      set({ batches: plan.batches, adjustments: plan.adjustments })
    } catch { /* keep fallback */ }
  },
  updateBatchStatus: async (batchId, status) => {
    // Optimistic update
    set((state) => ({
      batches: state.batches.map((b) =>
        b.id === batchId ? { ...b, status } : b
      ),
    }))
    try {
      await api.updateBatchStatus(batchId, status)
    } catch { /* optimistic stays */ }
  },
  adjustTrays: async (dishId, newTotal, reason) => {
    try {
      const adj = await api.adjustTrays(dishId, newTotal, reason)
      set((state) => ({ adjustments: [...state.adjustments, adj] }))
    } catch {
      // Fallback — create local adjustment
      const currentTrays = get().batches.filter(
        (b) => b.dishId === dishId && !b.isBackup
      ).length
      const adjustment: CookPlanAdjustment = {
        id: `adj-${Date.now()}`,
        dishId,
        previousTrays: currentTrays,
        newTrays: newTotal,
        reason,
        timestamp: new Date().toISOString(),
      }
      set((state) => ({ adjustments: [...state.adjustments, adjustment] }))
    }
  },

  // Prep List
  prepItems: PREP_ITEMS,
  fetchPrepItems: async (date) => {
    try {
      const prepItems = await api.getPrepItems(date)
      set({ prepItems })
    } catch { /* keep fallback */ }
  },
  togglePrepItem: async (itemId) => {
    const item = get().prepItems.find((p) => p.id === itemId)
    if (!item) return
    const newCompleted = !item.completed
    // Optimistic
    set((state) => ({
      prepItems: state.prepItems.map((p) =>
        p.id === itemId ? { ...p, completed: newCompleted } : p
      ),
    }))
    try {
      await api.togglePrepItem(itemId, newCompleted)
    } catch { /* optimistic stays */ }
  },

  // Waste
  wasteEntries: WASTE_ENTRIES,
  wasteSummary: WEEKLY_WASTE_SUMMARY,
  fetchWaste: async () => {
    try {
      const wasteEntries = await api.getWasteEntries()
      set({ wasteEntries })
    } catch { /* keep fallback */ }
  },
  fetchWasteSummary: async () => {
    try {
      const wasteSummary = await api.getWasteSummary()
      set({ wasteSummary })
    } catch { /* keep fallback */ }
  },
  addWasteEntry: async (dishId, kg, reason) => {
    try {
      const entry = await api.addWasteEntry(dishId, kg, reason)
      set((state) => ({ wasteEntries: [...state.wasteEntries, entry] }))
    } catch {
      // Fallback
      set((state) => ({
        wasteEntries: [
          ...state.wasteEntries,
          {
            id: `w-${Date.now()}`,
            dishId,
            date: state.currentDate,
            kg,
            reason,
            timestamp: new Date().toISOString(),
          },
        ],
      }))
    }
  },
  removeWasteEntry: async (entryId) => {
    // Optimistic
    set((state) => ({
      wasteEntries: state.wasteEntries.filter((e) => e.id !== entryId),
    }))
    try {
      await api.removeWasteEntry(entryId)
    } catch { /* optimistic stays */ }
  },

  // Impact
  impact: CURRENT_MONTH_IMPACT,
  weeklyImpact: WEEKLY_IMPACT,
  redirectItems: REDIRECT_ITEMS,
  fetchImpact: async () => {
    try {
      const impact = await api.getImpact()
      set({ impact })
    } catch { /* keep fallback */ }
  },
  fetchWeeklyImpact: async () => {
    try {
      const weeklyImpact = await api.getWeeklyImpact()
      set({ weeklyImpact })
    } catch { /* keep fallback */ }
  },
  fetchRedirects: async () => {
    try {
      const redirectItems = await api.getRedirects()
      set({ redirectItems })
    } catch { /* keep fallback */ }
  },

  // Current date
  currentDate: '2026-03-19',

  // API readiness
  apiReady: false,
  apiError: null,
  initFromApi: async () => {
    try {
      await api.health()

      // Check ML status & menu config first
      let menuConfigured = false
      try {
        const [mlStatus, menuConfig] = await Promise.all([
          api.getMlStatus(),
          api.getMenuConfig(),
        ])
        set({ mlStatus })
        menuConfigured = menuConfig.configured
        set({ menuConfigured })
        if (mlStatus.model_trained) {
          try {
            const availableMenuItems = await api.getAvailableMenuItems()
            set({ availableMenuItems })
          } catch { /* ignore */ }
        }
      } catch { /* ignore */ }

      // Load all initial data in parallel
      const state = get()
      await Promise.all([
        state.fetchDishes(),
        state.fetchForecasts(),
        state.fetchCookPlan(),
        state.fetchPrepItems(),
        state.fetchWaste(),
        state.fetchWasteSummary(),
        state.fetchImpact(),
        state.fetchWeeklyImpact(),
        state.fetchRedirects(),
      ])
      set({ apiReady: true, apiError: null })
    } catch {
      // Backend not running — frontend still works with static data
      console.warn('SmartBatch API not reachable — using static fallback data')
      set({ apiReady: false, apiError: 'Backend not reachable' })
    }
  },
}))
