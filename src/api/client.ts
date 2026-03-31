/**
 * SmartBatch API client.
 *
 * All calls go through the Vite dev proxy (/api → backend:8000).
 * In production, adjust the BASE_URL or use a reverse proxy.
 */

import type {
  Batch,
  BatchStatus,
  CookPlan,
  CookPlanAdjustment,
  DailyWasteSummary,
  Dish,
  DishForecast,
  ImpactMetrics,
  PrepItem,
  RedirectItem,
  WasteEntry,
  WasteReason,
  WeeklyImpact,
  Cafeteria,
} from '../types'

const BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    throw new Error(`API ${res.status}: ${res.statusText}`)
  }
  // 204 No Content
  if (res.status === 204) return undefined as unknown as T
  return res.json()
}

// ── Dishes ──────────────────────────────────────

export const api = {
  // Dishes
  getDishes: () => request<Dish[]>('/dishes'),
  getCafeteria: () => request<Cafeteria>('/dishes/cafeteria'),
  getDish: (id: string) => request<Dish>(`/dishes/${id}`),

  // Forecasts
  getForecasts: (date?: string) =>
    request<DishForecast[]>(`/forecasts${date ? `?date=${date}` : ''}`),
  getForecast: (dishId: string, date?: string) =>
    request<DishForecast>(`/forecasts/${dishId}${date ? `?date=${date}` : ''}`),

  // Cook Plan
  getCookPlan: (date?: string) =>
    request<CookPlan>(`/cook-plan${date ? `?date=${date}` : ''}`),
  updateBatchStatus: (batchId: string, status: BatchStatus) =>
    request<Batch>(`/cook-plan/batch/${batchId}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
  adjustTrays: (dishId: string, newTrays: number, reason: string) =>
    request<CookPlanAdjustment>('/cook-plan/adjust', {
      method: 'POST',
      body: JSON.stringify({ dishId, newTrays, reason }),
    }),

  // Prep List
  getPrepItems: (date?: string) =>
    request<PrepItem[]>(`/prep-list${date ? `?date=${date}` : ''}`),
  togglePrepItem: (itemId: string, completed: boolean) =>
    request<PrepItem>(`/prep-list/${itemId}`, {
      method: 'PATCH',
      body: JSON.stringify({ completed }),
    }),

  // Waste
  getWasteEntries: (date?: string) =>
    request<WasteEntry[]>(`/waste${date ? `?date=${date}` : ''}`),
  addWasteEntry: (dishId: string, kg: number, reason: WasteReason) =>
    request<WasteEntry>('/waste', {
      method: 'POST',
      body: JSON.stringify({ dishId, kg, reason }),
    }),
  removeWasteEntry: (entryId: string) =>
    request<void>(`/waste/${entryId}`, { method: 'DELETE' }),
  getWasteSummary: () => request<DailyWasteSummary[]>('/waste/summary'),

  // Impact
  getImpact: () => request<ImpactMetrics>('/impact'),
  getWeeklyImpact: () => request<WeeklyImpact[]>('/impact/weekly'),
  getRedirects: () => request<RedirectItem[]>('/impact/redirects'),

  // Health
  health: () => request<{ status: string }>('/health'),

  // ML
  getMlStatus: () => request<MlStatus>('/ml/status'),
  uploadCsv: async (file: File): Promise<CsvUploadResult> => {
    const formData = new FormData()
    formData.append('file', file)
    const res = await fetch(`${BASE}/ml/upload-csv`, {
      method: 'POST',
      body: formData,
    })
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }))
      throw new Error(err.detail || `Upload failed: ${res.status}`)
    }
    return res.json()
  },
  trainModel: (gridSearch = true) =>
    request<TrainResult>('/ml/train', {
      method: 'POST',
      body: JSON.stringify({ test_size: 0.2, grid_search: gridSearch }),
    }),
  predict: (items: PredictInput[]) =>
    request<{ status: string; predictions: PredictOutput[] }>('/ml/predict', {
      method: 'POST',
      body: JSON.stringify({ items }),
    }),
  getModelMetrics: () => request<ModelMetrics>('/ml/metrics'),

  // Admin
  resetDemo: () =>
    request<{ status: string; message: string }>('/admin/reset', {
      method: 'POST',
    }),
  getAdminInfo: () => request<AdminInfo>('/admin/info'),

  // Menu configuration
  getAvailableMenuItems: () => request<AvailableMenuItems>('/menu/available'),
  getMenuConfig: () => request<MenuConfigResponse>('/menu/config'),
  configureMenu: (config: MenuConfigRequest) =>
    request<MenuConfigureResult>('/menu/configure', {
      method: 'POST',
      body: JSON.stringify(config),
    }),
}

// ── ML types ────────────────────────────────────

export interface MlStatus {
  setup_step: string
  training_data_rows: number
  model_trained: boolean
  metrics: TrainMetrics | null
  dataset_stats: DatasetStats | null
}

export interface DatasetStats {
  rows: number
  menu_items: string[]
  restaurant_types: string[]
}

export interface CsvUploadResult {
  status: string
  rows: number
  menu_items: string[]
  restaurant_types: string[]
  meal_types: string[]
  weather_conditions: string[]
  columns: string[]
}

export interface TrainMetrics {
  mae: number
  rmse: number
  r2: number
  train_samples: number
  test_samples: number
  best_params: Record<string, number>
}

export interface TrainResult {
  status: string
  metrics: TrainMetrics
  feature_importance: { feature: string; importance: number }[]
}

export interface PredictInput {
  menu_item_name: string
  restaurant_type: string
  meal_type: string
  weather_condition: string
  has_promotion: number
  special_event: number
  typical_ingredient_cost: number
  observed_market_price: number
  actual_selling_price: number
}

export interface PredictOutput extends PredictInput {
  predicted_quantity: number
}

export interface ModelMetrics {
  metrics: TrainMetrics
  feature_importance: { feature: string; importance: number }[]
}

export interface AdminInfo {
  training_data_rows: number
  model_trained: boolean
  setup_step: string
  model_metrics: TrainMetrics | null
}

// ── Menu config types ───────────────────────────

export interface AvailableMenuItems {
  menu_items: string[]
  restaurant_types: string[]
  meal_types: string[]
  weather_conditions: string[]
  cost_defaults: Record<string, { typical_ingredient_cost: number; observed_market_price: number; actual_selling_price: number }>
}

export interface MenuConfigRequest {
  selected_items: string[]
  restaurant_type: string
  meal_type: string
  weather_condition: string
  has_promotion: boolean
  special_event: boolean
}

export interface MenuConfigResponse {
  configured: boolean
  selected_items?: string[]
  restaurant_type?: string
  meal_type?: string
  weather_condition?: string
  has_promotion?: boolean
  special_event?: boolean
  predictions?: PredictOutput[]
}

export interface MenuConfigureResult {
  status: string
  items: { menu_item_name: string; predicted_quantity: number }[]
  config: {
    restaurant_type: string
    meal_type: string
    weather_condition: string
    has_promotion: boolean
    special_event: boolean
  }
}
