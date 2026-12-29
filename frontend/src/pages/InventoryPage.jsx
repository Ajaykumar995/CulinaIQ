import { useCallback, useEffect, useState } from 'react'
import { Plus, Trash2, AlertTriangle, History } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

export default function InventoryPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()
  const [ingredients, setIngredients] = useState([])
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({
    name: '',
    unit: 'kg',
    current_stock: '',
    reorder_level: '5',
    unit_cost: '',
    expiry_date: '',
  })

  const fetchInventory = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const [ingRes, txRes] = await Promise.all([
        api.get(`/restaurants/${selectedRestaurantId}/ingredients`),
        api.get(`/restaurants/${selectedRestaurantId}/inventory-transactions`),
      ])
      setIngredients(ingRes.data)
      setTransactions(txRes.data)
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId])

  useEffect(() => {
    fetchInventory()
  }, [fetchInventory])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading ingredient inventory..." />

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/ingredients`, {
        name: form.name,
        unit: form.unit,
        current_stock: Number(form.current_stock),
        reorder_level: Number(form.reorder_level || 5),
        unit_cost: Number(form.unit_cost || 0),
        expiry_date: form.expiry_date || null,
      })
      setForm({ name: '', unit: 'kg', current_stock: '', reorder_level: '5', unit_cost: '', expiry_date: '' })
      showToast('Ingredient added')
      fetchInventory()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to add ingredient', 'error')
    }
  }

  const handleAdjust = async (id, delta) => {
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/ingredients/${id}/adjust`, {
        transaction_type: delta > 0 ? 'purchase' : 'usage',
        quantity_change: delta,
        notes: delta > 0 ? 'Manual restock purchase' : 'Manual kitchen usage',
      })
      showToast(delta > 0 ? 'Stock increased' : 'Stock deducted')
      fetchInventory()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Stock update failed', 'error')
    }
  }

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete "${name}"?`)) return
    await api.delete(`/restaurants/${selectedRestaurantId}/ingredients/${id}`)
    showToast(`Deleted "${name}"`)
    fetchInventory()
  }

  const lowStockCount = ingredients.filter((i) => i.is_low_stock).length
  const expiryAlertCount = ingredients.filter((i) => i.expiry_status !== 'ok').length

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Ingredient Inventory</h1>
          <p className="text-sm text-slate-500">
            Track stock, expiry dates, and automatic recipe-based consumption from daily sales.
          </p>
        </div>
        {(lowStockCount > 0 || expiryAlertCount > 0) && (
          <div className="inline-flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800">
            <AlertTriangle className="h-4 w-4 text-amber-600" />
            <span>{lowStockCount} low stock &middot; {expiryAlertCount} expiring/expired</span>
          </div>
        )}
      </div>

      <form onSubmit={handleAdd} className="rounded-xl border border-slate-200 bg-white p-5 grid grid-cols-1 sm:grid-cols-6 gap-3">
        <input
          type="text"
          required
          placeholder="Ingredient *"
          value={form.name}
          onChange={(e) => setForm({ ...form, name: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        />
        <select
          value={form.unit}
          onChange={(e) => setForm({ ...form, unit: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="kg">kg</option>
          <option value="liter">liter</option>
          <option value="pcs">pcs</option>
          <option value="grams">grams</option>
        </select>
        <input
          type="number"
          step="0.1"
          min="0"
          required
          placeholder="Stock"
          value={form.current_stock}
          onChange={(e) => setForm({ ...form, current_stock: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        />
        <input
          type="number"
          step="0.1"
          min="0"
          placeholder="Reorder Level"
          value={form.reorder_level}
          onChange={(e) => setForm({ ...form, reorder_level: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={form.expiry_date}
          onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
          title="Expiry Date"
        />
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
        >
          <Plus className="h-4 w-4" /> Add
        </button>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Ingredient</th>
              <th className="px-5 py-3">Stock</th>
              <th className="px-5 py-3">Reorder Level</th>
              <th className="px-5 py-3">Expiry</th>
              <th className="px-5 py-3">Alerts</th>
              <th className="px-5 py-3 text-right">Quick Adjust</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {ingredients.map((ing) => (
              <tr key={ing.id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 font-medium text-slate-900">{ing.name}</td>
                <td className="px-5 py-3 font-medium">{ing.current_stock} {ing.unit}</td>
                <td className="px-5 py-3 text-slate-500">{ing.reorder_level} {ing.unit}</td>
                <td className="px-5 py-3 text-slate-600">{ing.expiry_date || '—'}</td>
                <td className="px-5 py-3 space-x-1.5">
                  {ing.is_low_stock && (
                    <span className="rounded-full bg-amber-50 border border-amber-200 px-2 py-0.5 text-xs text-amber-800">
                      Low Stock
                    </span>
                  )}
                  {ing.expiry_status === 'expired' && (
                    <span className="rounded-full bg-red-50 border border-red-200 px-2 py-0.5 text-xs text-red-700">
                      Expired
                    </span>
                  )}
                  {ing.expiry_status === 'near_expiry' && (
                    <span className="rounded-full bg-orange-50 border border-orange-200 px-2 py-0.5 text-xs text-orange-700">
                      Near Expiry
                    </span>
                  )}
                  {!ing.is_low_stock && ing.expiry_status === 'ok' && (
                    <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-xs text-emerald-700">
                      Healthy
                    </span>
                  )}
                </td>
                <td className="px-5 py-3 text-right space-x-1.5">
                  <button
                    onClick={() => handleAdjust(ing.id, -1)}
                    className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-100"
                  >
                    -1
                  </button>
                  <button
                    onClick={() => handleAdjust(ing.id, 5)}
                    className="rounded border border-slate-200 px-2 py-0.5 text-xs hover:bg-slate-100"
                  >
                    +5
                  </button>
                  <button
                    onClick={() => handleDelete(ing.id, ing.name)}
                    className="rounded p-1 text-slate-400 hover:text-red-600"
                  >
                    <Trash2 className="h-3.5 w-3.5 inline" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Purchase & Consumption History */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
          <History className="h-4 w-4 text-slate-600" />
          <h2 className="text-sm font-semibold text-slate-900">Purchase &amp; Consumption Log</h2>
        </div>
        <div className="divide-y divide-slate-100 max-h-72 overflow-y-auto">
          {transactions.length === 0 ? (
            <p className="px-5 py-6 text-sm text-slate-400 text-center">No inventory transactions yet.</p>
          ) : (
            transactions.map((tx) => (
              <div key={tx.id} className="px-5 py-2.5 flex items-center justify-between text-sm">
                <div>
                  <span className="font-medium text-slate-900">{tx.ingredient_name}</span>
                  <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600 capitalize">
                    {tx.transaction_type}
                  </span>
                  {tx.notes && <span className="ml-2 text-xs text-slate-500">— {tx.notes}</span>}
                </div>
                <span className={`font-medium ${tx.quantity_change >= 0 ? 'text-emerald-600' : 'text-red-600'}`}>
                  {tx.quantity_change >= 0 ? `+${tx.quantity_change}` : tx.quantity_change}
                </span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
