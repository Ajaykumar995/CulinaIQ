import { useCallback, useEffect, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

const CATEGORIES = ['Main Course', 'Breads', 'Rice Bowl', 'Bowls', 'Wraps', 'Beverages', 'Desserts', 'Starters']

export default function MenuPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [filterCat, setFilterCat] = useState('')
  const [form, setForm] = useState({ name: '', category: 'Main Course', selling_price: '', cost_price: '' })

  const fetchMenu = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const { data } = await api.get(`/restaurants/${selectedRestaurantId}/menu`)
      setItems(data)
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId])

  useEffect(() => {
    fetchMenu()
  }, [fetchMenu])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading menu..." />

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/menu`, {
        name: form.name,
        category: form.category,
        selling_price: Number(form.selling_price),
        cost_price: Number(form.cost_price || 0),
      })
      setForm({ name: '', category: 'Main Course', selling_price: '', cost_price: '' })
      showToast('Dish added to menu')
      fetchMenu()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to add dish', 'error')
    }
  }

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Remove "${name}" from menu?`)) return
    await api.delete(`/restaurants/${selectedRestaurantId}/menu/${id}`)
    showToast(`Deleted "${name}"`)
    fetchMenu()
  }

  const filtered = filterCat ? items.filter((i) => i.category === filterCat) : items

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Menu Management</h1>
          <p className="text-sm text-slate-500">Add and organize dishes, categories, and pricing.</p>
        </div>
        <select
          value={filterCat}
          onChange={(e) => setFilterCat(e.target.value)}
          className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">All Categories</option>
          {[...new Set(items.map((i) => i.category))].map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </div>

      <form onSubmit={handleAdd} className="rounded-xl border border-slate-200 bg-white p-5 grid grid-cols-1 sm:grid-cols-5 gap-3">
        <input
          type="text"
          required
          placeholder="Dish Name *"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="sm:col-span-2 rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
        />
        <select
          value={form.category}
          onChange={(e) => setForm({ ...form, category: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        >
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <input
          type="number"
          step="0.01"
          min="0"
          required
          placeholder="Price (₹)"
          value={form.selling_price}
          onChange={(e) => setForm({ ...form, selling_price: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
        />
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
        >
          <Plus className="h-4 w-4" /> Add Dish
        </button>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">Category</th>
              <th className="px-5 py-3">Selling Price</th>
              <th className="px-5 py-3">Cost Price</th>
              <th className="px-5 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.map((item) => (
              <tr key={item.id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 font-medium text-slate-900">{item.name}</td>
                <td className="px-5 py-3">
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                    {item.category}
                  </span>
                </td>
                <td className="px-5 py-3 text-slate-700">₹{Number(item.selling_price).toFixed(2)}</td>
                <td className="px-5 py-3 text-slate-500">₹{Number(item.cost_price).toFixed(2)}</td>
                <td className="px-5 py-3 text-right">
                  <button
                    onClick={() => handleDelete(item.id, item.name)}
                    className="rounded p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-10 text-center text-slate-400">
                  No menu items found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
