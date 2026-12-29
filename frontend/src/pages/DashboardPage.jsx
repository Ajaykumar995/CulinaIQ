import { useEffect, useState } from 'react'
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { UtensilsCrossed, TrendingUp, Sparkles, Trash2, AlertTriangle, Lightbulb } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { LoadingState, NoRestaurantState } from '../components/PageState'

export default function DashboardPage() {
  const { selectedRestaurantId, activeRestaurant } = useAuth()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [salesPeriod, setSalesPeriod] = useState('weekly')

  useEffect(() => {
    if (!selectedRestaurantId) {
      setLoading(false)
      return
    }
    setLoading(true)
    api
      .get(`/restaurants/${selectedRestaurantId}/dashboard`)
      .then((res) => setData(res.data))
      .finally(() => setLoading(false))
  }, [selectedRestaurantId])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading dashboard metrics..." />
  if (!data) return null

  const cards = [
    {
      label: 'Active Dishes',
      value: data.total_dishes,
      sub: `${data.total_ingredients} tracked ingredients`,
      icon: UtensilsCrossed,
      color: 'text-slate-700 bg-slate-100',
    },
    {
      label: 'Latest Daily Sales',
      value: `${data.latest_sales_portions} portions`,
      sub: data.latest_sale_date ? `₹${data.latest_sales_revenue} on ${data.latest_sale_date}` : 'No sales recorded yet',
      icon: TrendingUp,
      color: 'text-blue-700 bg-blue-50',
    },
    {
      label: 'Tomorrow ML Forecast',
      value: `${data.tomorrow_recommended_prep} portions`,
      sub: `Raw RF estimate: ${data.tomorrow_predicted_portions} (${data.tomorrow_date})`,
      icon: Sparkles,
      color: 'text-emerald-700 bg-emerald-50',
    },
    {
      label: 'Actual Waste & Loss',
      value: `${data.actual_waste_portions} units (₹${data.actual_waste_loss.toFixed(2)})`,
      sub: `Simulated demo waste: ${data.simulated_waste_portions} units`,
      icon: Trash2,
      color: 'text-red-700 bg-red-50',
    },
  ]

  const periodData = salesPeriod === 'weekly' ? data.weekly_sales : data.monthly_sales

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            {activeRestaurant?.name} — Overview
          </h1>
          <p className="text-sm text-slate-500">
            Actual vs predicted demand, waste financial impact, inventory alerts, and smart recommendations.
          </p>
        </div>
        {(data.low_stock_count > 0 || data.near_expiry_count > 0) && (
          <div className="inline-flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            <span>
              {data.low_stock_count} low-stock &middot; {data.near_expiry_count} near-expiry alerts
            </span>
          </div>
        )}
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {cards.map((c) => {
          const Icon = c.icon
          return (
            <div key={c.label} className="rounded-xl border border-slate-200 bg-white p-5 shadow-2xs">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500">{c.label}</span>
                <span className={`rounded-lg p-2 ${c.color}`}>
                  <Icon className="h-4 w-4" />
                </span>
              </div>
              <div className="mt-3 text-2xl font-semibold text-slate-900">{c.value}</div>
              <div className="mt-1 text-xs text-slate-500">{c.sub}</div>
            </div>
          )
        })}
      </div>

      {/* Actual vs Predicted & Weekly/Monthly Analytics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Actual Sales vs ML Predicted Demand</h2>
          {data.actual_vs_predicted.length === 0 ? (
            <p className="text-sm text-slate-400 py-12 text-center">Record sales to compare against ML forecasts.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={data.actual_vs_predicted}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
                  <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="actual" name="Actual Sold" stroke="#2563eb" strokeWidth={2} connectNulls />
                  <Line type="monotone" dataKey="predicted" name="ML Predicted" stroke="#059669" strokeWidth={2} strokeDasharray="4 4" connectNulls />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-slate-900">
              {salesPeriod === 'weekly' ? 'Weekly' : 'Monthly'} Sales Analytics
            </h2>
            <div className="flex rounded-lg bg-slate-100 p-0.5 text-xs">
              {['weekly', 'monthly'].map((p) => (
                <button
                  key={p}
                  onClick={() => setSalesPeriod(p)}
                  className={`px-2.5 py-1 rounded-md capitalize font-medium ${
                    salesPeriod === p ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-600'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
          {periodData.length === 0 ? (
            <p className="text-sm text-slate-400 py-12 text-center">No sales analytics yet.</p>
          ) : (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={periodData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} stroke="#64748b" />
                  <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                  <Tooltip />
                  <Bar dataKey="portions" name="Portions Sold" fill="#0f766e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      {/* Top Selling vs Most Wasted Dishes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Top-Selling Dishes (14 Days)</h2>
          {data.top_dishes.length === 0 ? (
            <p className="text-sm text-slate-400 py-8 text-center">No dish sales yet.</p>
          ) : (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.top_dishes} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 11 }} stroke="#64748b" />
                  <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} stroke="#64748b" />
                  <Tooltip />
                  <Bar dataKey="sold" name="Portions Sold" fill="#059669" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Most-Wasted Dishes</h2>
          {data.most_wasted_dishes.length === 0 ? (
            <p className="text-sm text-slate-400 py-8 text-center">No dish waste recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {data.most_wasted_dishes.map((d) => (
                <div key={d.name} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-4 py-2.5 text-sm">
                  <span className="font-medium text-slate-900">{d.name}</span>
                  <div className="text-right">
                    <span className="font-semibold text-red-600">{d.wasted} portions</span>
                    <span className="ml-2 text-xs text-slate-500">(₹{d.loss.toFixed(2)} loss)</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Smart Recommendations & Recent Activities */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <div className="flex items-center gap-2 mb-3">
            <Lightbulb className="h-4 w-4 text-amber-500" />
            <h2 className="text-sm font-semibold text-slate-900">Smart Recommendations</h2>
          </div>
          {data.smart_recommendations.length === 0 ? (
            <p className="text-sm text-slate-400">Add menu items, recipes, and sales to generate recommendations.</p>
          ) : (
            <div className="space-y-2.5">
              {data.smart_recommendations.map((rec, idx) => (
                <div key={idx} className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                  <div className="font-semibold text-slate-900">{rec.title}</div>
                  <div className="text-slate-600 mt-0.5">{rec.reason}</div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-sm font-semibold text-slate-900 mb-3">Recent Inventory Activities</h2>
          {data.recent_activities.length === 0 ? (
            <p className="text-sm text-slate-400">No recent inventory transactions.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {data.recent_activities.map((a) => (
                <div key={a.id} className="py-2.5 flex items-center justify-between text-sm">
                  <div>
                    <span className="font-medium text-slate-800">{a.ingredient}</span>
                    <span className="ml-2 text-xs rounded-full bg-slate-100 px-2 py-0.5 text-slate-600 capitalize">
                      {a.type}
                    </span>
                    {a.notes && <span className="ml-2 text-xs text-slate-500">— {a.notes}</span>}
                  </div>
                  <span className={`font-medium ${a.quantity_change >= 0 ? 'text-emerald-600' : 'text-red-600'}`}>
                    {a.quantity_change >= 0 ? `+${a.quantity_change}` : a.quantity_change}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
