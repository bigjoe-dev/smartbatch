import { useState, useEffect } from 'react'
import {
  ChefHat,
  Check,
  Cloud,
  Sun,
  CloudRain,
  Megaphone,
  PartyPopper,
  Loader2,
  Sparkles,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import { useStore } from '../../store/useStore'
import type { MenuConfigRequest } from '../../api/client'

const WEATHER_ICONS: Record<string, React.ReactNode> = {
  Sunny: <Sun size={14} />,
  Cloudy: <Cloud size={14} />,
  Rainy: <CloudRain size={14} />,
}

export default function MenuConfigurator({ onConfigured }: { onConfigured?: () => void }) {
  const availableMenuItems = useStore((s) => s.availableMenuItems)
  const configureMenu = useStore((s) => s.configureMenu)
  const mlStatus = useStore((s) => s.mlStatus)

  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [restaurantType, setRestaurantType] = useState('')
  const [mealType, setMealType] = useState('')
  const [weather, setWeather] = useState('')
  const [hasPromotion, setHasPromotion] = useState(false)
  const [specialEvent, setSpecialEvent] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showAdvanced, setShowAdvanced] = useState(false)

  // Set defaults when available items load
  useEffect(() => {
    if (availableMenuItems) {
      if (!restaurantType && availableMenuItems.restaurant_types.length > 0) {
        setRestaurantType(availableMenuItems.restaurant_types[0])
      }
      if (!mealType && availableMenuItems.meal_types.length > 0) {
        setMealType(availableMenuItems.meal_types.find(m => m === 'Lunch') || availableMenuItems.meal_types[0])
      }
      if (!weather && availableMenuItems.weather_conditions.length > 0) {
        setWeather(availableMenuItems.weather_conditions.find(w => w === 'Sunny') || availableMenuItems.weather_conditions[0])
      }
    }
  }, [availableMenuItems, restaurantType, mealType, weather])

  if (!availableMenuItems || !mlStatus?.model_trained) return null

  const toggleItem = (item: string) => {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(item)) next.delete(item)
      else next.add(item)
      return next
    })
  }

  const selectAll = () => {
    if (selected.size === availableMenuItems.menu_items.length) {
      setSelected(new Set())
    } else {
      setSelected(new Set(availableMenuItems.menu_items))
    }
  }

  const handleConfigure = async () => {
    if (selected.size === 0) {
      setError('Select at least one menu item')
      return
    }
    setLoading(true)
    setError(null)
    try {
      const config: MenuConfigRequest = {
        selected_items: Array.from(selected),
        restaurant_type: restaurantType,
        meal_type: mealType,
        weather_condition: weather,
        has_promotion: hasPromotion,
        special_event: specialEvent,
      }
      await configureMenu(config)
      onConfigured?.()
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to configure menu')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-surface rounded-2xl shadow-sm overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-neutral-900/5 bg-primary/[.03]">
        <div className="flex items-center gap-2 mb-1">
          <ChefHat size={20} className="text-primary" />
          <h2 className="text-base font-bold text-neutral-900">Configure Today's Menu</h2>
        </div>
        <p className="text-sm text-neutral-900/50">
          Select meals to serve and set conditions. ML will predict demand for each dish.
        </p>
      </div>

      {/* Menu item selection */}
      <div className="p-4 border-b border-neutral-900/5">
        <div className="flex items-center justify-between mb-3">
          <span className="text-sm font-semibold text-neutral-900">
            Menu Items ({selected.size}/{availableMenuItems.menu_items.length})
          </span>
          <button
            onClick={selectAll}
            className="text-xs font-medium text-primary tap-feedback"
          >
            {selected.size === availableMenuItems.menu_items.length ? 'Deselect All' : 'Select All'}
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {availableMenuItems.menu_items.map((item) => {
            const isSelected = selected.has(item)
            return (
              <button
                key={item}
                onClick={() => toggleItem(item)}
                className={`
                  flex items-center gap-1.5 px-3 py-2 rounded-xl text-sm font-medium
                  transition-colors tap-feedback
                  ${isSelected
                    ? 'bg-primary text-white'
                    : 'bg-neutral-900/[.04] text-neutral-900/70 hover:bg-neutral-900/[.08]'
                  }
                `}
              >
                {isSelected && <Check size={14} />}
                {item}
              </button>
            )
          })}
        </div>
      </div>

      {/* Conditions */}
      <div className="p-4 border-b border-neutral-900/5">
        <div className="grid grid-cols-3 gap-3">
          {/* Weather */}
          <div>
            <label className="block text-xs font-medium text-neutral-900/50 mb-1.5">Weather</label>
            <div className="space-y-1">
              {availableMenuItems.weather_conditions.map((w) => (
                <button
                  key={w}
                  onClick={() => setWeather(w)}
                  className={`w-full flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors tap-feedback ${
                    weather === w ? 'bg-primary/10 text-primary' : 'text-neutral-900/50 hover:bg-neutral-900/5'
                  }`}
                >
                  {WEATHER_ICONS[w] || <Cloud size={14} />}
                  {w}
                </button>
              ))}
            </div>
          </div>

          {/* Meal type */}
          <div>
            <label className="block text-xs font-medium text-neutral-900/50 mb-1.5">Meal Type</label>
            <div className="space-y-1">
              {availableMenuItems.meal_types.map((m) => (
                <button
                  key={m}
                  onClick={() => setMealType(m)}
                  className={`w-full px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors tap-feedback text-left ${
                    mealType === m ? 'bg-primary/10 text-primary' : 'text-neutral-900/50 hover:bg-neutral-900/5'
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          {/* Toggles */}
          <div className="space-y-2">
            <label className="block text-xs font-medium text-neutral-900/50 mb-1.5">Specials</label>
            <button
              onClick={() => setHasPromotion(!hasPromotion)}
              className={`w-full flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors tap-feedback ${
                hasPromotion ? 'bg-accent/10 text-accent' : 'text-neutral-900/50 hover:bg-neutral-900/5'
              }`}
            >
              <Megaphone size={14} />
              Promotion
            </button>
            <button
              onClick={() => setSpecialEvent(!specialEvent)}
              className={`w-full flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-colors tap-feedback ${
                specialEvent ? 'bg-accent/10 text-accent' : 'text-neutral-900/50 hover:bg-neutral-900/5'
              }`}
            >
              <PartyPopper size={14} />
              Event
            </button>
          </div>
        </div>

        {/* Advanced: Restaurant type */}
        <button
          onClick={() => setShowAdvanced(!showAdvanced)}
          className="mt-3 flex items-center gap-1 text-xs font-medium text-neutral-900/40 tap-feedback"
        >
          {showAdvanced ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
          Restaurant Type
        </button>
        {showAdvanced && (
          <div className="flex flex-wrap gap-1.5 mt-2">
            {availableMenuItems.restaurant_types.map((rt) => (
              <button
                key={rt}
                onClick={() => setRestaurantType(rt)}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-colors tap-feedback ${
                  restaurantType === rt ? 'bg-primary/10 text-primary' : 'text-neutral-900/40 hover:bg-neutral-900/5'
                }`}
              >
                {rt}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Action */}
      <div className="p-4">
        {error && (
          <p className="text-sm text-danger mb-3">{error}</p>
        )}
        <button
          onClick={handleConfigure}
          disabled={loading || selected.size === 0}
          className="w-full h-12 bg-primary text-white font-semibold rounded-xl tap-feedback hover:bg-primary/90 transition-colors disabled:opacity-40 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          {loading ? (
            <>
              <Loader2 size={18} className="animate-spin" />
              Predicting…
            </>
          ) : (
            <>
              <Sparkles size={18} />
              Predict Demand for {selected.size} Item{selected.size !== 1 ? 's' : ''}
            </>
          )}
        </button>
      </div>
    </div>
  )
}
