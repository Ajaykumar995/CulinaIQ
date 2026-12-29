import { useEffect, useState } from 'react'
import { Download } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

export default function ReportsPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!selectedRestaurantId) return
    setLoading(true)
    api
      .get(`/restaurants/${selectedRestaurantId}/reports/summary`)
      .then((res) => setSummary(res.data))
      .finally(() => setLoading(false))
  }, [selectedRestaurantId])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Generating reports..." />

  const downloadCsv = async (reportType) => {
    try {
      const response = await api.get(`/restaurants/${selectedRestaurantId}/reports/export`, {
        params: { report_type: reportType },
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `foodsaver_${reportType}_report.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      showToast(`Downloaded ${reportType} CSV report`)
    } catch {
      showToast('Failed to download CSV report', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Reports & Exports</h1>
          <p className="text-sm text-slate-500">Download CSV reports and compare predicted vs actual demand.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {['sales', 'waste', 'inventory', 'predictions'].map((type) => (
            <button
              key={type}
              onClick={() => downloadCsv(type)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 capitalize"
            >
              <Download className="h-3.5 w-3.5" /> {type} CSV
            </button>
          ))}
        </div>
      </div>

      {/* Category Revenue Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="text-sm font-semibold text-slate-900 mb-4">Revenue by Dish Category (₹)</h2>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={summary?.category_breakdown || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="category" tick={{ fontSize: 11 }} stroke="#64748b" />
              <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
              <Tooltip />
              <Bar dataKey="revenue" fill="#059669" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Predicted vs Actual Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">Predicted vs Actual Sales</h2>
        </div>
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Date</th>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">ML Predicted</th>
              <th className="px-5 py-3">Actual Sold</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {summary?.predicted_vs_actual.map((row, i) => (
              <tr key={i}>
                <td className="px-5 py-3 text-slate-600">{row.date}</td>
                <td className="px-5 py-3 font-medium text-slate-900">{row.dish}</td>
                <td className="px-5 py-3 text-emerald-700 font-medium">{row.predicted}</td>
                <td className="px-5 py-3 text-slate-700">{row.actual !== null ? row.actual : 'Pending'}</td>
              </tr>
            ))}
            {(!summary?.predicted_vs_actual || summary.predicted_vs_actual.length === 0) && (
              <tr>
                <td colSpan={4} className="px-5 py-8 text-center text-slate-400">
                  Run a demand forecast first to populate comparison records.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
