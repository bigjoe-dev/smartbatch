import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Upload,
  FileSpreadsheet,
  Brain,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
  Loader2,
  BarChart3,
} from 'lucide-react'
import { api } from '../api/client'
import { useStore } from '../store/useStore'
import type { CsvUploadResult, TrainResult } from '../api/client'

type Step = 'upload' | 'preview' | 'train' | 'done'

export default function SetupWizardPage() {
  const navigate = useNavigate()
  const fetchMlStatus = useStore((s) => s.fetchMlStatus)
  const fetchAvailableMenuItems = useStore((s) => s.fetchAvailableMenuItems)
  const [step, setStep] = useState<Step>('upload')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadResult, setUploadResult] = useState<CsvUploadResult | null>(null)
  const [training, setTraining] = useState(false)
  const [trainResult, setTrainResult] = useState<TrainResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [dragActive, setDragActive] = useState(false)

  // ── File handling ─────────────────────
  const handleFile = useCallback((f: File) => {
    setFile(f)
    setError(null)
  }, [])

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setDragActive(false)
      const f = e.dataTransfer.files[0]
      if (f && f.name.endsWith('.csv')) handleFile(f)
      else setError('Please drop a .csv file')
    },
    [handleFile]
  )

  // ── Upload ────────────────────────────
  const handleUpload = async () => {
    if (!file) return
    setUploading(true)
    setError(null)
    try {
      const result = await api.uploadCsv(file)
      setUploadResult(result)
      setStep('preview')
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  // ── Train ─────────────────────────────
  const handleTrain = async () => {
    setTraining(true)
    setError(null)
    try {
      const result = await api.trainModel(true)
      setTrainResult(result)
      // Refresh store so dashboard shows ML options immediately
      await fetchMlStatus()
      await fetchAvailableMenuItems()
      setStep('done')
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Training failed')
    } finally {
      setTraining(false)
    }
  }

  // ── Stepper ───────────────────────────
  const steps: { key: Step; label: string; icon: React.ReactNode }[] = [
    { key: 'upload', label: 'Upload', icon: <Upload size={16} /> },
    { key: 'preview', label: 'Preview', icon: <FileSpreadsheet size={16} /> },
    { key: 'train', label: 'Train', icon: <Brain size={16} /> },
    { key: 'done', label: 'Done', icon: <CheckCircle2 size={16} /> },
  ]
  const stepIndex = steps.findIndex((s) => s.key === step)

  return (
    <div className="min-h-screen bg-neutral-100 flex flex-col">
      {/* Header */}
      <div className="bg-surface border-b border-neutral-900/5 px-6 py-5">
        <div className="max-w-lg mx-auto">
          <div className="flex items-center gap-3 mb-1">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center">
              <span className="text-lg font-bold text-white">SB</span>
            </div>
            <div>
              <h1 className="text-lg font-bold text-neutral-900">SmartBatch Setup</h1>
              <p className="text-xs text-neutral-900/50">Configure your ML prediction model</p>
            </div>
          </div>
        </div>
      </div>

      {/* Step progress */}
      <div className="bg-surface border-b border-neutral-900/5 px-6 py-3">
        <div className="max-w-lg mx-auto flex items-center gap-2">
          {steps.map((s, i) => (
            <div key={s.key} className="flex items-center gap-2 flex-1">
              <div
                className={`flex items-center gap-1.5 text-xs font-medium ${
                  i <= stepIndex ? 'text-primary' : 'text-neutral-900/30'
                }`}
              >
                <div
                  className={`w-6 h-6 rounded-full flex items-center justify-center ${
                    i < stepIndex
                      ? 'bg-primary text-white'
                      : i === stepIndex
                        ? 'bg-primary/10 text-primary'
                        : 'bg-neutral-900/5 text-neutral-900/30'
                  }`}
                >
                  {s.icon}
                </div>
                <span className="hidden sm:inline">{s.label}</span>
              </div>
              {i < steps.length - 1 && (
                <div
                  className={`flex-1 h-0.5 rounded-full ${
                    i < stepIndex ? 'bg-primary' : 'bg-neutral-900/10'
                  }`}
                />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 px-6 py-6">
        <div className="max-w-lg mx-auto">
          {error && (
            <div className="mb-4 p-3 bg-danger/10 text-danger rounded-xl text-sm flex items-center gap-2">
              <AlertCircle size={16} />
              {error}
            </div>
          )}

          {step === 'upload' && (
            <UploadStep
              file={file}
              dragActive={dragActive}
              uploading={uploading}
              onFile={handleFile}
              onDrop={handleDrop}
              onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
              onDragLeave={() => setDragActive(false)}
              onUpload={handleUpload}
              onSkip={() => navigate('/login')}
            />
          )}

          {step === 'preview' && uploadResult && (
            <PreviewStep result={uploadResult} onNext={() => setStep('train')} />
          )}

          {step === 'train' && (
            <TrainStep training={training} onTrain={handleTrain} />
          )}

          {step === 'done' && trainResult && (
            <DoneStep result={trainResult} onContinue={() => navigate('/login')} />
          )}
        </div>
      </div>
    </div>
  )
}

// ── Step components ──────────────────────────────

function UploadStep({
  file,
  dragActive,
  uploading,
  onFile,
  onDrop,
  onDragOver,
  onDragLeave,
  onUpload,
  onSkip,
}: {
  file: File | null
  dragActive: boolean
  uploading: boolean
  onFile: (f: File) => void
  onDrop: (e: React.DragEvent) => void
  onDragOver: (e: React.DragEvent) => void
  onDragLeave: () => void
  onUpload: () => void
  onSkip: () => void
}) {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-neutral-900">Upload Training Data</h2>
        <p className="text-sm text-neutral-900/50 mt-1">
          Upload a CSV file with restaurant sales data to train the demand prediction model.
        </p>
      </div>

      <div
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        className={`border-2 border-dashed rounded-2xl p-8 text-center transition-colors ${
          dragActive
            ? 'border-primary bg-primary/5'
            : 'border-neutral-900/15 hover:border-primary/50'
        }`}
      >
        <Upload size={40} className="mx-auto mb-3 text-neutral-900/30" />
        <p className="text-sm text-neutral-900/70 mb-2">
          Drag &amp; drop your CSV file here, or
        </p>
        <label className="inline-block cursor-pointer px-4 py-2 bg-primary text-white rounded-xl text-sm font-medium hover:bg-primary/90 transition-colors">
          Browse Files
          <input
            type="file"
            accept=".csv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0]
              if (f) onFile(f)
            }}
          />
        </label>
      </div>

      {file && (
        <div className="flex items-center gap-3 bg-surface rounded-xl p-3 border border-neutral-900/5">
          <FileSpreadsheet size={20} className="text-primary" />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-neutral-900 truncate">{file.name}</p>
            <p className="text-xs text-neutral-900/50">
              {(file.size / 1024).toFixed(1)} KB
            </p>
          </div>
        </div>
      )}

      <div className="flex items-center gap-3">
        <button
          onClick={onUpload}
          disabled={!file || uploading}
          className="flex-1 h-12 bg-primary text-white font-semibold rounded-xl tap-feedback hover:bg-primary/90 transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {uploading ? (
            <>
              <Loader2 size={18} className="animate-spin" />
              Uploading…
            </>
          ) : (
            <>
              Upload &amp; Continue
              <ArrowRight size={18} />
            </>
          )}
        </button>
      </div>

      <button
        onClick={onSkip}
        className="w-full text-center text-sm text-neutral-900/50 hover:text-primary transition-colors py-2"
      >
        Skip setup — use demo data
      </button>

      <div className="bg-surface rounded-xl p-4 border border-neutral-900/5">
        <h3 className="text-sm font-semibold text-neutral-900 mb-2">Expected CSV Columns</h3>
        <div className="flex flex-wrap gap-1.5">
          {[
            'date', 'restaurant_id', 'restaurant_type', 'menu_item_name',
            'meal_type', 'key_ingredients_tags', 'typical_ingredient_cost',
            'observed_market_price', 'actual_selling_price', 'quantity_sold',
            'has_promotion', 'special_event', 'weather_condition',
          ].map((col) => (
            <span
              key={col}
              className="text-[10px] font-mono bg-neutral-900/5 text-neutral-900/60 px-1.5 py-0.5 rounded"
            >
              {col}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}

function PreviewStep({
  result,
  onNext,
}: {
  result: CsvUploadResult
  onNext: () => void
}) {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-neutral-900">Data Preview</h2>
        <p className="text-sm text-neutral-900/50 mt-1">
          Your dataset has been uploaded successfully. Review the summary below.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <StatCard label="Total Rows" value={result.rows.toLocaleString()} />
        <StatCard label="Menu Items" value={result.menu_items.length.toString()} />
        <StatCard label="Restaurant Types" value={result.restaurant_types.length.toString()} />
        <StatCard label="Columns" value={result.columns.length.toString()} />
      </div>

      <div className="bg-surface rounded-xl p-4 border border-neutral-900/5 space-y-3">
        <TagGroup label="Menu Items" items={result.menu_items} />
        <TagGroup label="Restaurant Types" items={result.restaurant_types} />
        <TagGroup label="Meal Types" items={result.meal_types} />
        <TagGroup label="Weather Conditions" items={result.weather_conditions} />
      </div>

      <button
        onClick={onNext}
        className="w-full h-12 bg-primary text-white font-semibold rounded-xl tap-feedback hover:bg-primary/90 transition-colors flex items-center justify-center gap-2"
      >
        Continue to Training
        <ArrowRight size={18} />
      </button>
    </div>
  )
}

function TrainStep({
  training,
  onTrain,
}: {
  training: boolean
  onTrain: () => void
}) {
  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-neutral-900">Train Prediction Model</h2>
        <p className="text-sm text-neutral-900/50 mt-1">
          Train an XGBoost model with GridSearchCV hyperparameter tuning on your uploaded data.
        </p>
      </div>

      <div className="bg-surface rounded-xl p-6 border border-neutral-900/5 text-center">
        {training ? (
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-primary/10 rounded-full flex items-center justify-center">
              <Brain size={32} className="text-primary animate-pulse" />
            </div>
            <div>
              <p className="font-semibold text-neutral-900">Training in progress…</p>
              <p className="text-sm text-neutral-900/50 mt-1">
                Running GridSearchCV with cross-validation. This may take a minute.
              </p>
            </div>
            <Loader2 size={24} className="mx-auto text-primary animate-spin" />
          </div>
        ) : (
          <div className="space-y-4">
            <div className="w-16 h-16 mx-auto bg-primary/10 rounded-full flex items-center justify-center">
              <Brain size={32} className="text-primary" />
            </div>
            <div>
              <p className="font-semibold text-neutral-900">Ready to Train</p>
              <p className="text-sm text-neutral-900/50 mt-1">
                The model will use OneHotEncoding for categorical features and XGBoost Regressor
                to predict <span className="font-mono text-primary">quantity_sold</span>.
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="bg-surface rounded-xl p-4 border border-neutral-900/5">
        <h3 className="text-sm font-semibold text-neutral-900 mb-2">Model Configuration</h3>
        <div className="space-y-1.5 text-xs text-neutral-900/60">
          <div className="flex justify-between">
            <span>Algorithm</span>
            <span className="font-medium text-neutral-900">XGBoost Regressor</span>
          </div>
          <div className="flex justify-between">
            <span>Hyperparameter Tuning</span>
            <span className="font-medium text-neutral-900">GridSearchCV (3-fold)</span>
          </div>
          <div className="flex justify-between">
            <span>Test Split</span>
            <span className="font-medium text-neutral-900">20%</span>
          </div>
          <div className="flex justify-between">
            <span>Param Grid</span>
            <span className="font-medium text-neutral-900">
              n_estimators, learning_rate, max_depth
            </span>
          </div>
        </div>
      </div>

      <button
        onClick={onTrain}
        disabled={training}
        className="w-full h-12 bg-primary text-white font-semibold rounded-xl tap-feedback hover:bg-primary/90 transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2"
      >
        {training ? (
          <>
            <Loader2 size={18} className="animate-spin" />
            Training…
          </>
        ) : (
          <>
            <Brain size={18} />
            Start Training
          </>
        )}
      </button>
    </div>
  )
}

function DoneStep({
  result,
  onContinue,
}: {
  result: TrainResult
  onContinue: () => void
}) {
  const { metrics, feature_importance } = result

  return (
    <div className="space-y-4">
      <div>
        <h2 className="text-xl font-bold text-neutral-900">Model Trained!</h2>
        <p className="text-sm text-neutral-900/50 mt-1">
          Your XGBoost model is ready. Here are the performance metrics.
        </p>
      </div>

      <div className="bg-success/10 rounded-xl p-4 flex items-center gap-3">
        <CheckCircle2 size={24} className="text-success" />
        <div>
          <p className="text-sm font-semibold text-success">Training Complete</p>
          <p className="text-xs text-success/70">
            R² = {metrics.r2.toFixed(4)} — {metrics.train_samples} train / {metrics.test_samples}{' '}
            test samples
          </p>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-3">
        <MetricBox label="MAE" value={metrics.mae.toFixed(2)} />
        <MetricBox label="RMSE" value={metrics.rmse.toFixed(2)} />
        <MetricBox label="R²" value={metrics.r2.toFixed(4)} />
      </div>

      {/* Best params */}
      <div className="bg-surface rounded-xl p-4 border border-neutral-900/5">
        <h3 className="text-sm font-semibold text-neutral-900 mb-2">Best Parameters</h3>
        <div className="space-y-1.5 text-xs text-neutral-900/60">
          {Object.entries(metrics.best_params).map(([k, v]) => (
            <div key={k} className="flex justify-between">
              <span className="font-mono">{k}</span>
              <span className="font-medium text-neutral-900">{v}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Feature importance */}
      {feature_importance.length > 0 && (
        <div className="bg-surface rounded-xl p-4 border border-neutral-900/5">
          <h3 className="text-sm font-semibold text-neutral-900 mb-3 flex items-center gap-1.5">
            <BarChart3 size={14} />
            Top Features
          </h3>
          <div className="space-y-2">
            {feature_importance.slice(0, 10).map((f) => (
              <div key={f.feature} className="flex items-center gap-2">
                <span className="text-[10px] font-mono text-neutral-900/50 w-28 truncate text-right">
                  {f.feature}
                </span>
                <div className="flex-1 h-2 bg-neutral-900/5 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary rounded-full"
                    style={{
                      width: `${(f.importance / feature_importance[0].importance) * 100}%`,
                    }}
                  />
                </div>
                <span className="text-[10px] font-mono text-neutral-900/50 w-12 text-right">
                  {f.importance.toFixed(4)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <button
        onClick={onContinue}
        className="w-full h-12 bg-primary text-white font-semibold rounded-xl tap-feedback hover:bg-primary/90 transition-colors flex items-center justify-center gap-2"
      >
        Continue to SmartBatch
        <ArrowRight size={18} />
      </button>
    </div>
  )
}

// ── Shared small components ─────────────────────

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-surface rounded-xl p-3 border border-neutral-900/5 text-center">
      <p className="text-xl font-bold text-neutral-900">{value}</p>
      <p className="text-[10px] text-neutral-900/50 mt-0.5">{label}</p>
    </div>
  )
}

function TagGroup({ label, items }: { label: string; items: string[] }) {
  return (
    <div>
      <p className="text-xs font-medium text-neutral-900/50 mb-1">{label}</p>
      <div className="flex flex-wrap gap-1">
        {items.map((item) => (
          <span
            key={item}
            className="text-[11px] bg-primary/5 text-primary px-2 py-0.5 rounded-full"
          >
            {item}
          </span>
        ))}
      </div>
    </div>
  )
}

function MetricBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-surface rounded-xl p-3 border border-neutral-900/5 text-center">
      <p className="text-lg font-bold text-neutral-900 tabular-nums">{value}</p>
      <p className="text-[10px] text-neutral-900/50 font-medium mt-0.5">{label}</p>
    </div>
  )
}
