import { useCallback, useEffect, useMemo, useState } from 'react'
import { Plus, Upload, Download, Pencil, Trash2, Check, X, FileSpreadsheet } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

const getTodayISO = () => new Date().toISOString().slice(0, 10)

export default function SalesPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()

  const [sales, setSales] = useState([])
  const [menu, setMenu] = useState([])
  const [loading, setLoading] = useState(true)

  // Filters
  const [filters, setFilters] = useState({
    start_date: '',
    end_date: '',
    menu_item_id: '',
    category: '',
    search: '',
  })

  // Record sale form (auto-selects today's date)
  const [form, setForm] = useState({
    menu_item_id: '',
    sale_date: getTodayISO(),
    quantity_sold: '',
    mode: 'increment',
    notes: '',
  })

  // CSV Import state
  const [csvFile, setCsvFile] = useState(null)
  const [csvMode, setCsvMode] = useState('increment')
  const [importing, setImporting] = useState(false)
  const [importSummary, setImportSummary] = useState(null)

  // Inline edit state
  const [editingId, setEditingId] = useState(null)
  const [editValues, setEditValues] = useState({ sale_date: '', quantity_sold: '', notes: '' })

  const fetchData = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const params = {}
      if (filters.start_date) params.start_date = filters.start_date
      if (filters.end_date) params.end_date = filters.end_date
      if (filters.menu_item_id) params.menu_item_id = filters.menu_item_id
      if (filters.category) params.category = filters.category
      if (filters.search) params.search = filters.search

      const [salesRes, menuRes] = await Promise.all([
        api.get(`/restaurants/${selectedRestaurantId}/sales`, { params }),
        api.get(`/restaurants/${selectedRestaurantId}/menu`),
      ])
      setSales(salesRes.data)
      setMenu(menuRes.data)
      if (menuRes.data.length > 0) {
        setForm((f) => ({ ...f, menu_item_id: f.menu_item_id || String(menuRes.data[0].id) }))
      }
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId, filters])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  const trendData = useMemo(() => {
    const byDate = {}
    for (const s of sales) {
      byDate[s.sale_date] = (byDate[s.sale_date] || 0) + s.quantity_sold
    }
    return Object.entries(byDate)
      .sort(([a], [b]) => a.localeCompare(b))
      .slice(-30)
      .map(([date, portions]) => ({ date, portions }))
  }, [sales])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading sales history..." />

  const handleRecord = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/sales`, {
        menu_item_id: Number(form.menu_item_id),
        sale_date: form.sale_date,
        quantity_sold: Number(form.quantity_sold),
        mode: form.mode,
        notes: form.notes || null,
      })
      setForm((f) => ({ ...f, quantity_sold: '', notes: '', sale_date: getTodayISO() }))
      showToast(form.mode === 'increment' ? 'Added to daily sales total' : 'Daily sale recorded')
      fetchData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to record sale', 'error')
    }
  }

  const handleImportCsv = async (e) => {
    e.preventDefault()
    if (!csvFile) {
      showToast('Please select a CSV file first', 'error')
      return
    }
    setImporting(true)
    try {
      const fd = new FormData()
      fd.append('file', csvFile)
      fd.append('mode', csvMode)
      const { data } = await api.post(`/restaurants/${selectedRestaurantId}/sales/import-csv`, fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setImportSummary(data)
      setCsvFile(null)
      showToast(`CSV imported: ${data.inserted} inserted, ${data.updated} updated`)
      fetchData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'CSV import failed', 'error')
    } finally {
      setImporting(false)
    }
  }

  const downloadTemplate = () => {
    const sampleDish = menu[0]?.name || 'Chicken Biryani'
    const csvContent = `date,dish,quantity,notes\n${getTodayISO()},${sampleDish},25,Lunch POS export\n`
    const blob = new Blob([csvContent], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'pos_sales_template.csv'
    a.click()
    URL.revokeObjectURL(url)
  }

  const startEdit = (sale) => {
    setEditingId(sale.id)
    setEditValues({
      sale_date: sale.sale_date,
      quantity_sold: String(sale.quantity_sold),
      notes: sale.notes || '',
    })
  }

  const saveEdit = async (saleId) => {
    try {
      await api.put(`/restaurants/${selectedRestaurantId}/sales/${saleId}`, {
        sale_date: editValues.sale_date,
        quantity_sold: Number(editValues.quantity_sold),
        notes: editValues.notes,
      })
      setEditingId(null)
      showToast('Sale record updated')
      fetchData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Update failed', 'error')
    }
  }

  const handleDelete = async (saleId, dishName, saleDate) => {
    if (!window.confirm(`Delete sale record for "${dishName}" on ${saleDate}?`)) return
    try {
      await api.delete(`/restaurants/${selectedRestaurantId}/sales/${saleId}`)
      showToast('Sale record deleted')
      fetchData()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Delete failed', 'error')
    }
  }

  const categories = [...new Set(menu.map((m) => m.category))]

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Sales Management</h1>
          <p className="text-sm text-slate-500">
            Record daily sales (increment or overwrite), import POS CSV exports, and manage historical records.
          </p>
        </div>
        <button
          type="button"
          onClick={downloadTemplate}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <Download className="h-3.5 w-3.5" /> Sample POS CSV
        </button>
      </div>

      {/* Record Sale Form */}
      <form onSubmit={handleRecord} className="rounded-xl border border-slate-200 bg-white p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-semibold text-slate-900">Record Daily Sale</h2>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-500">If date already exists:</span>
            <select
              value={form.mode}
              onChange={(e) => setForm({ ...form, mode: e.target.value })}
              className="rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700"
            >
              <option value="increment">Add to existing total (Increment)</option>
              <option value="overwrite">Replace existing total (Overwrite)</option>
              <option value="strict">Reject duplicate (Strict)</option>
            </select>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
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
          <input
            type="date"
            required
            value={form.sale_date}
            onChange={(e) => setForm({ ...form, sale_date: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="number"
            min="0"
            required
            placeholder="Portions Sold"
            value={form.quantity_sold}
            onChange={(e) => setForm({ ...form, quantity_sold: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <input
            type="text"
            placeholder="Notes (optional)"
            value={form.notes}
            onChange={(e) => setForm({ ...form, notes: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
          >
            <Plus className="h-4 w-4" /> Record Sale
          </button>
        </div>
      </form>

      {/* POS CSV Import */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="h-4 w-4 text-emerald-600" />
          <h2 className="text-sm font-semibold text-slate-900">Import Sales from POS CSV</h2>
        </div>
        <form onSubmit={handleImportCsv} className="flex flex-wrap items-center gap-3">
          <input
            type="file"
            accept=".csv"
            onChange={(e) => setCsvFile(e.target.files?.[0] || null)}
            className="text-sm text-slate-600 file:mr-3 file:rounded-lg file:border file:border-slate-200 file:bg-slate-50 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-slate-700 hover:file:bg-slate-100"
          />
          <select
            value={csvMode}
            onChange={(e) => setCsvMode(e.target.value)}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          >
            <option value="increment">Increment existing</option>
            <option value="overwrite">Overwrite existing</option>
            <option value="skip">Skip duplicates</option>
          </select>
          <button
            type="submit"
            disabled={importing}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <Upload className="h-4 w-4" />
            <span>{importing ? 'Importing...' : 'Upload & Import CSV'}</span>
          </button>
        </form>

        {importSummary && (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs space-y-2">
            <div className="flex flex-wrap gap-4 font-medium text-slate-800">
              <span>Total Rows: {importSummary.total_rows}</span>
              <span className="text-emerald-700">Inserted: {importSummary.inserted}</span>
              <span className="text-blue-700">Updated: {importSummary.updated}</span>
              <span className="text-amber-700">Skipped: {importSummary.skipped}</span>
            </div>
            {importSummary.errors.length > 0 && (
              <ul className="list-disc pl-5 text-red-600 space-y-0.5">
                {importSummary.errors.map((err, i) => (
                  <li key={i}>Row {err.row}: {err.reason}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>

      {/* Filters & Trend Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
          <input
            type="date"
            value={filters.start_date}
            onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            title="Start Date"
          />
          <input
            type="date"
            value={filters.end_date}
            onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
            title="End Date"
          />
          <select
            value={filters.menu_item_id}
            onChange={(e) => setFilters({ ...filters, menu_item_id: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          >
            <option value="">All Dishes</option>
            {menu.map((m) => (
              <option key={m.id} value={m.id}>{m.name}</option>
            ))}
          </select>
          <select
            value={filters.category}
            onChange={(e) => setFilters({ ...filters, category: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
          <input
            type="text"
            placeholder="Search dish..."
            value={filters.search}
            onChange={(e) => setFilters({ ...filters, search: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
          />
        </div>

        {trendData.length > 0 && (
          <div className="h-52 pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#64748b" />
                <YAxis tick={{ fontSize: 11 }} stroke="#64748b" />
                <Tooltip />
                <Area type="monotone" dataKey="portions" stroke="#059669" fill="#d1fae5" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* Sales Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Date</th>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">Category</th>
              <th className="px-5 py-3">Quantity</th>
              <th className="px-5 py-3">Revenue</th>
              <th className="px-5 py-3">Notes</th>
              <th className="px-5 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {sales.slice(0, 100).map((s) => (
              <tr key={s.id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 text-slate-600">
                  {editingId === s.id ? (
                    <input
                      type="date"
                      value={editValues.sale_date}
                      onChange={(e) => setEditValues({ ...editValues, sale_date: e.target.value })}
                      className="rounded border border-slate-300 px-2 py-1 text-xs"
                    />
                  ) : (
                    s.sale_date
                  )}
                </td>
                <td className="px-5 py-3 font-medium text-slate-900">{s.menu_item_name}</td>
                <td className="px-5 py-3 text-slate-500">{s.category}</td>
                <td className="px-5 py-3 font-medium text-slate-900">
                  {editingId === s.id ? (
                    <input
                      type="number"
                      min="0"
                      value={editValues.quantity_sold}
                      onChange={(e) => setEditValues({ ...editValues, quantity_sold: e.target.value })}
                      className="w-20 rounded border border-slate-300 px-2 py-1 text-xs"
                    />
                  ) : (
                    s.quantity_sold
                  )}
                </td>
                <td className="px-5 py-3 text-emerald-700 font-medium">₹{s.total_revenue.toFixed(2)}</td>
                <td className="px-5 py-3 text-xs text-slate-500">
                  {editingId === s.id ? (
                    <input
                      type="text"
                      value={editValues.notes}
                      onChange={(e) => setEditValues({ ...editValues, notes: e.target.value })}
                      className="w-full rounded border border-slate-300 px-2 py-1 text-xs"
                    />
                  ) : (
                    s.notes || '—'
                  )}
                </td>
                <td className="px-5 py-3 text-right space-x-1">
                  {editingId === s.id ? (
                    <>
                      <button onClick={() => saveEdit(s.id)} className="rounded p-1 text-emerald-600 hover:bg-emerald-50">
                        <Check className="h-4 w-4 inline" />
                      </button>
                      <button onClick={() => setEditingId(null)} className="rounded p-1 text-slate-400 hover:bg-slate-100">
                        <X className="h-4 w-4 inline" />
                      </button>
                    </>
                  ) : (
                    <>
                      <button onClick={() => startEdit(s)} className="rounded p-1 text-slate-400 hover:text-slate-700 hover:bg-slate-100">
                        <Pencil className="h-4 w-4 inline" />
                      </button>
                      <button
                        onClick={() => handleDelete(s.id, s.menu_item_name, s.sale_date)}
                        className="rounded p-1 text-slate-400 hover:text-red-600 hover:bg-red-50"
                      >
                        <Trash2 className="h-4 w-4 inline" />
                      </button>
                    </>
                  )}
                </td>
              </tr>
            ))}
            {sales.length === 0 && (
              <tr>
                <td colSpan={7} className="px-5 py-10 text-center text-slate-400">
                  No sales match your current filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
