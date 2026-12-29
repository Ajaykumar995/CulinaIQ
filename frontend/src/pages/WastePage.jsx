import { useCallback, useEffect, useState } from 'react'
import { Plus, AlertTriangle, Trash2, DollarSign } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

const getTodayISO = () => new Date().toISOString().slice(0, 10)

export default function WastePage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()

  const [wasteList, setWasteList] = useState([])
  const [analytics, setAnalytics] = useState(null)
  const [riskList, setRiskList] = useState([])
  const [menu, setMenu] = useState([])
  const [ingredients, setIngredients] = useState([])
  const [loading, setLoading] = useState(true)
  const [periodView, setPeriodView] = useState('daily')

  const [form, setForm] = useState({
    waste_type: 'dish',
    menu_item_id: '',
    ingredient_id: '',
    waste_date: getTodayISO(),
    quantity_wasted: '',
    unit: 'portions',
    planned_quantity: '',
    estimated_loss: '',
    reason: 'Over-preparation',
  })

  const fetchAll = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const [wRes, aRes, rRes, mRes, iRes] = await Promise.all([
        api.get(`/restaurants/${selectedRestaurantId}/waste`),
        api.get(`/restaurants/${selectedRestaurantId}/waste/analytics`),
        api.get(`/restaurants/${selectedRestaurantId}/waste/risk-analysis`),
        api.get(`/restaurants/${selectedRestaurantId}/menu`),
        api.get(`/restaurants/${selectedRestaurantId}/ingredients`),
      ])
      setWasteList(wRes.data)
      setAnalytics(aRes.data)
      setRiskList(rRes.data)
      setMenu(mRes.data)
      setIngredients(iRes.data)
      setForm((f) => ({
        ...f,
        menu_item_id: f.menu_item_id || (mRes.data[0]?.id ? String(mRes.data[0].id) : ''),
        ingredient_id: f.ingredient_id || (iRes.data[0]?.id ? String(iRes.data[0].id) : ''),
      }))
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId])

  useEffect(() => {
    fetchAll()
  }, [fetchAll])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading food waste analytics..." />

  const handleRecord = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/waste`, {
        waste_type: form.waste_type,
        menu_item_id: form.waste_type === 'dish' ? Number(form.menu_item_id) : null,
        ingredient_id: form.waste_type === 'ingredient' ? Number(form.ingredient_id) : null,
        waste_date: form.waste_date,
        quantity_wasted: Number(form.quantity_wasted),
        unit: form.unit,
        planned_quantity: Number(form.planned_quantity || 0),
        estimated_loss: form.estimated_loss !== '' ? Number(form.estimated_loss) : null,
        reason: form.reason,
        is_simulated: false,
      })
      setForm((f) => ({ ...f, quantity_wasted: '', planned_quantity: '', estimated_loss: '' }))
      showToast('Food waste record logged')
      fetchAll()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to record waste', 'error')
    }
  }

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this waste record?')) return
    await api.delete(`/restaurants/${selectedRestaurantId}/waste/${id}`)
    showToast('Waste record deleted')
    fetchAll()
  }

  const chartData = analytics?.[periodView] || []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Food Waste Tracking & Analytics</h1>
        <p className="text-sm text-slate-500">
          Log wasted dishes or ingredients, monitor financial loss, and inspect daily, weekly, and monthly trends.
        </p>
      </div>

      {/* Summary KPI Cards */}
      {analytics && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Actual Recorded Waste</span>
              <Trash2 className="h-4 w-4 text-red-500" />
            </div>
            <div className="mt-2 text-2xl font-semibold text-slate-900">
              {analytics.summary.actual_wasted_quantity} units
            </div>
            <div className="mt-1 text-xs text-slate-500">
              Simulated demo data: {analytics.summary.simulated_wasted_quantity} units
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Estimated Financial Loss (Actual)</span>
              <DollarSign className="h-4 w-4 text-amber-600" />
            </div>
            <div className="mt-2 text-2xl font-semibold text-red-600">
              ₹{analytics.summary.actual_financial_loss.toFixed(2)}
            </div>
            <div className="mt-1 text-xs text-slate-500">
              Simulated demo loss: ₹{analytics.summary.simulated_financial_loss.toFixed(2)}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5">
            <div className="flex items-center justify-between text-xs font-medium text-slate-500">
              <span>Top Wasted Item</span>
              <AlertTriangle className="h-4 w-4 text-amber-600" />
            </div>
            <div className="mt-2 text-lg font-semibold text-slate-900 truncate">
              {analytics.top_wasted_dishes[0]?.name || analytics.top_wasted_ingredients[0]?.name || 'None yet'}
            </div>
            <div className="mt-1 text-xs text-slate-500">
              {analytics.top_wasted_dishes[0]
                ? `${analytics.top_wasted_dishes[0].quantity} ${analytics.top_wasted_dishes[0].unit} wasted`
                : 'Log waste to track top offenders'}
            </div>
          </div>
        </div>
      )}

      {/* Log Waste Form */}
      <form onSubmit={handleRecord} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-900">Record Food Waste</h2>
          <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setForm({ ...form, waste_type: 'dish', unit: 'portions' })}
              className={`px-3 py-1 rounded-md font-medium ${
                form.waste_type === 'dish' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-600'
              }`}
            >
              Dish Waste
            </button>
            <button
              type="button"
              onClick={() => {
                const firstIng = ingredients[0]
                setForm({ ...form, waste_type: 'ingredient', unit: firstIng?.unit || 'kg' })
              }}
              className={`px-3 py-1 rounded-md font-medium ${
                form.waste_type === 'ingredient' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-600'
              }`}
            >
              Ingredient Waste
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-6 gap-3">
          {form.waste_type === 'dish' ? (
            <select
              required
              value={form.menu_item_id}
              onChange={(e) => setForm({ ...form, menu_item_id: e.target.value })}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            >
              <option value="">Select Dish</option>
              {menu.map((m) => (
                <option key={m.id} value={m.id}>{m.name}</option>
              ))}
            </select>
          ) : (
            <select
              required
              value={form.ingredient_id}
              onChange={(e) => {
                const ing = ingredients.find((i) => String(i.id) === e.target.value)
                setForm({ ...form, ingredient_id: e.target.value, unit: ing?.unit || 'kg' })
              }}
              className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
            >
              <option value="">Select Ingredient</option>
              {ingredients.map((i) => (
                <option key={i.id} value={i.id}>{i.name} ({i.unit})</option>
              ))}
            </select>
          )}

          <input
            type="date"
            required
            value={form.waste_date}
            onChange={(e) => setForm({ ...form, waste_date: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="number"
            step="0.1"
            min="0.1"
            required
            placeholder={`Qty (${form.unit})`}
            value={form.quantity_wasted}
            onChange={(e) => setForm({ ...form, quantity_wasted: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="number"
            step="0.01"
            min="0"
            placeholder="Loss ₹ (auto if blank)"
            value={form.estimated_loss}
            onChange={(e) => setForm({ ...form, estimated_loss: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Reason"
            value={form.reason}
            onChange={(e) => setForm({ ...form, reason: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
          >
            <Plus className="h-4 w-4" /> Log Waste
          </button>
        </div>
      </form>

      {/* Daily / Weekly / Monthly Waste Trend Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-slate-900">Waste Trends ({periodView})</h2>
          <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
            {['daily', 'weekly', 'monthly'].map((p) => (
              <button
                key={p}
                onClick={() => setPeriodView(p)}
                className={`px-3 py-1 rounded-md capitalize font-medium ${
                  periodView === p ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-600'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>
        {chartData.length === 0 ? (
          <p className="text-sm text-slate-400 py-10 text-center">No waste trend data yet.</p>
        ) : (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip />
                <Bar dataKey="quantity" name="Wasted Qty" fill="#ef4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Rule-Based Waste Risk Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 text-amber-600" />
          <h2 className="text-sm font-semibold text-slate-900">Dish Waste Risk Indicators</h2>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">Total Wasted</th>
              <th className="px-5 py-3">Financial Loss</th>
              <th className="px-5 py-3">Risk Level</th>
              <th className="px-5 py-3">Explanation</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {riskList.map((r) => (
              <tr key={r.menu_item_id}>
                <td className="px-5 py-3 font-medium text-slate-900">{r.menu_item_name}</td>
                <td className="px-5 py-3">{r.total_wasted_portions} portions</td>
                <td className="px-5 py-3 text-red-600 font-medium">₹{r.total_financial_loss.toFixed(2)}</td>
                <td className="px-5 py-3">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      r.risk_level === 'High'
                        ? 'bg-red-50 text-red-700 border border-red-200'
                        : r.risk_level === 'Medium'
                        ? 'bg-amber-50 text-amber-800 border border-amber-200'
                        : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    }`}
                  >
                    {r.risk_level}
                  </span>
                </td>
                <td className="px-5 py-3 text-xs text-slate-500">{r.rule_reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Waste Log */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">Waste Log (Actual vs Simulated Demo)</h2>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Date</th>
              <th className="px-5 py-3">Type</th>
              <th className="px-5 py-3">Item</th>
              <th className="px-5 py-3">Quantity</th>
              <th className="px-5 py-3">Est. Loss</th>
              <th className="px-5 py-3">Reason</th>
              <th className="px-5 py-3">Source</th>
              <th className="px-5 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {wasteList.map((w) => (
              <tr key={w.id}>
                <td className="px-5 py-3 text-slate-600">{w.waste_date}</td>
                <td className="px-5 py-3 capitalize text-xs text-slate-500">{w.waste_type}</td>
                <td className="px-5 py-3 font-medium text-slate-900">{w.item_name}</td>
                <td className="px-5 py-3 font-medium text-red-600">{w.quantity_wasted} {w.unit}</td>
                <td className="px-5 py-3 text-slate-700">₹{w.estimated_loss.toFixed(2)}</td>
                <td className="px-5 py-3 text-slate-500">{w.reason}</td>
                <td className="px-5 py-3">
                  {w.is_simulated ? (
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600">Simulated Demo</span>
                  ) : (
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-xs text-emerald-700">Actual</span>
                  )}
                </td>
                <td className="px-5 py-3 text-right">
                  <button onClick={() => handleDelete(w.id)} className="rounded p-1 text-slate-400 hover:text-red-600">
                    <Trash2 className="h-4 w-4 inline" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
