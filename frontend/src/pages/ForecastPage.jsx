import { useCallback, useEffect, useState } from 'react'
import { Sparkles, RefreshCw, ShoppingBag, CheckCircle2, Lightbulb } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

export default function ForecastPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10)

  const [forecastDate, setForecastDate] = useState(tomorrow)
  const [forecast, setForecast] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)

  const loadForecast = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const [fcRes, mRes] = await Promise.all([
        api.get(`/restaurants/${selectedRestaurantId}/forecast`, {
          params: { forecast_date: forecastDate },
        }),
        api.get('/ml/metrics'),
      ])
      setForecast(fcRes.data)
      setMetrics(mRes.data)
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to load forecast', 'error')
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId, forecastDate, showToast])

  useEffect(() => {
    loadForecast()
  }, [loadForecast])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Running Random Forest demand forecast..." />

  const handleRunForecast = async () => {
    setRunning(true)
    try {
      const { data } = await api.post(`/restaurants/${selectedRestaurantId}/forecast`, {
        forecast_date: forecastDate,
      })
      setForecast(data)
      showToast(`Forecast updated for ${forecastDate}`)
    } catch (err) {
      showToast(err.response?.data?.detail || 'Forecast failed', 'error')
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">ML Demand Forecast &amp; Smart Recommendations</h1>
          <p className="text-sm text-slate-500">
            Scikit-learn Random Forest Regressor with weekday/weekend awareness and recipe-based purchasing.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <input
            type="date"
            value={forecastDate}
            onChange={(e) => setForecastDate(e.target.value)}
            className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm"
          />
          <button
            onClick={handleRunForecast}
            disabled={running}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${running ? 'animate-spin' : ''}`} />
            <span>Run Forecast</span>
          </button>
        </div>
      </div>

      {/* Model Transparency Card */}
      {metrics && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-700">
          <div className="flex items-center gap-2 font-medium text-emerald-900">
            <Sparkles className="h-4 w-4 text-emerald-600" />
            <span>Model: {metrics.model_type} ({metrics.model_version})</span>
          </div>
          <div className="flex flex-wrap gap-4">
            <span><strong>MAE:</strong> {metrics.mae} portions/day</span>
            <span><strong>RMSE:</strong> {metrics.rmse} portions/day</span>
            {metrics.r2 !== null && metrics.r2 !== undefined && <span><strong>R²:</strong> {metrics.r2}</span>}
            {metrics.mape_pct !== null && metrics.mape_pct !== undefined && <span><strong>MAPE:</strong> {metrics.mape_pct}%</span>}
            <span><strong>Baseline Lag-1 MAE:</strong> {metrics.baseline_lag1_mae}</span>
          </div>
        </div>
      )}

      {/* Dish Predictions Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-900">
            Predicted Dish Demand ({forecast?.forecast_date})
          </h2>
          <span className="text-xs font-medium text-slate-600">
            Total Recommended Prep: <strong>{forecast?.total_recommended_prep} portions</strong>
          </span>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">Recent 4-Day Avg</th>
              <th className="px-5 py-3">ML Predicted</th>
              <th className="px-5 py-3">Recommended Prep</th>
              <th className="px-5 py-3">Why This Recommendation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {forecast?.predictions.map((p) => (
              <tr key={p.menu_item_id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 font-medium text-slate-900">
                  {p.menu_item_name}
                  <div className="text-[11px] text-slate-400 font-normal">{p.category}</div>
                </td>
                <td className="px-5 py-3 text-slate-600">{p.recent_avg_sales} portions</td>
                <td className="px-5 py-3 text-emerald-700 font-medium">{p.predicted_quantity}</td>
                <td className="px-5 py-3">
                  <span className="rounded-md bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                    {p.recommended_prep_quantity} portions
                  </span>
                </td>
                <td className="px-5 py-3 text-xs text-slate-500 max-w-xs">{p.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Smart Ingredient Recommendations */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
          <ShoppingBag className="h-4 w-4 text-slate-700" />
          <h2 className="text-sm font-semibold text-slate-900">
            Smart Ingredient Requirements &amp; Purchasing Plan
          </h2>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Ingredient</th>
              <th className="px-5 py-3">Required</th>
              <th className="px-5 py-3">In Stock</th>
              <th className="px-5 py-3">Buy</th>
              <th className="px-5 py-3">Status</th>
              <th className="px-5 py-3">Reason</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {forecast?.ingredient_recommendations.map((ing) => (
              <tr key={ing.ingredient_id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 font-medium text-slate-900">{ing.ingredient_name}</td>
                <td className="px-5 py-3 text-slate-700">{ing.required_quantity} {ing.unit}</td>
                <td className="px-5 py-3 text-slate-600">{ing.current_stock} {ing.unit}</td>
                <td className="px-5 py-3 font-semibold text-slate-900">
                  {ing.recommended_purchase > 0 ? `${ing.recommended_purchase} ${ing.unit}` : '—'}
                </td>
                <td className="px-5 py-3">
                  {ing.status === 'Order Needed' ? (
                    <span className="inline-flex items-center rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-xs font-medium text-amber-800">
                      Order Needed
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-xs font-medium text-emerald-700">
                      <CheckCircle2 className="h-3 w-3" /> Sufficient
                    </span>
                  )}
                </td>
                <td className="px-5 py-3 text-xs text-slate-500 max-w-xs">{ing.reason}</td>
              </tr>
            ))}
            {forecast?.ingredient_recommendations.length === 0 && (
              <tr>
                <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                  Link ingredients to dishes in the Recipes page to calculate purchase recommendations.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Actionable Smart Recommendations Feed */}
      {forecast?.smart_recommendations?.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Lightbulb className="h-4 w-4 text-amber-500" />
            <h2 className="text-sm font-semibold text-slate-900">All Smart Recommendations</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {forecast.smart_recommendations.map((rec, idx) => (
              <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-xs space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-slate-900">{rec.title}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-medium capitalize ${
                      rec.priority === 'high'
                        ? 'bg-red-50 text-red-700 border border-red-200'
                        : rec.priority === 'medium'
                        ? 'bg-amber-50 text-amber-800 border border-amber-200'
                        : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    }`}
                  >
                    {rec.category.replace('_', ' ')}
                  </span>
                </div>
                <div className="text-slate-700">{rec.action}</div>
                <div className="text-slate-500"><strong>Reason:</strong> {rec.reason}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
