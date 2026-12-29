import { useCallback, useEffect, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'
import { LoadingState, NoRestaurantState } from '../components/PageState'

export default function RecipesPage() {
  const { selectedRestaurantId } = useAuth()
  const { showToast } = useToast()
  const [recipes, setRecipes] = useState([])
  const [menu, setMenu] = useState([])
  const [ingredients, setIngredients] = useState([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ menu_item_id: '', ingredient_id: '', quantity_required: '' })

  const fetchAll = useCallback(async () => {
    if (!selectedRestaurantId) return
    setLoading(true)
    try {
      const [recRes, menuRes, ingRes] = await Promise.all([
        api.get(`/restaurants/${selectedRestaurantId}/recipes`),
        api.get(`/restaurants/${selectedRestaurantId}/menu`),
        api.get(`/restaurants/${selectedRestaurantId}/ingredients`),
      ])
      setRecipes(recRes.data)
      setMenu(menuRes.data)
      setIngredients(ingRes.data)
    } finally {
      setLoading(false)
    }
  }, [selectedRestaurantId])

  useEffect(() => {
    fetchAll()
  }, [fetchAll])

  if (!selectedRestaurantId) return <NoRestaurantState />
  if (loading) return <LoadingState text="Loading recipes..." />

  const handleSave = async (e) => {
    e.preventDefault()
    try {
      await api.post(`/restaurants/${selectedRestaurantId}/recipes`, {
        menu_item_id: Number(form.menu_item_id),
        ingredient_id: Number(form.ingredient_id),
        quantity_required: Number(form.quantity_required),
      })
      setForm({ menu_item_id: '', ingredient_id: '', quantity_required: '' })
      showToast('Recipe mapping saved')
      fetchAll()
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to save recipe', 'error')
    }
  }

  const handleDelete = async (id) => {
    await api.delete(`/restaurants/${selectedRestaurantId}/recipes/${id}`)
    showToast('Recipe ingredient removed')
    fetchAll()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Recipe Management</h1>
        <p className="text-sm text-slate-500">Define ingredient quantities per portion so ML forecasts calculate exact purchase needs.</p>
      </div>

      <form onSubmit={handleSave} className="rounded-xl border border-slate-200 bg-white p-5 grid grid-cols-1 sm:grid-cols-4 gap-3">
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
        <select
          required
          value={form.ingredient_id}
          onChange={(e) => setForm({ ...form, ingredient_id: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        >
          <option value="">Select Ingredient</option>
          {ingredients.map((i) => (
            <option key={i.id} value={i.id}>{i.name} ({i.unit})</option>
          ))}
        </select>
        <input
          type="number"
          step="0.001"
          min="0.001"
          required
          placeholder="Qty per portion"
          value={form.quantity_required}
          onChange={(e) => setForm({ ...form, quantity_required: e.target.value })}
          className="rounded-lg border border-slate-200 px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
        >
          <Plus className="h-4 w-4" /> Link Ingredient
        </button>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs font-medium uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="px-5 py-3">Dish</th>
              <th className="px-5 py-3">Ingredient</th>
              <th className="px-5 py-3">Quantity / Portion</th>
              <th className="px-5 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {recipes.map((r) => (
              <tr key={r.id} className="hover:bg-slate-50/60">
                <td className="px-5 py-3 font-medium text-slate-900">{r.menu_item_name}</td>
                <td className="px-5 py-3 text-slate-700">{r.ingredient_name}</td>
                <td className="px-5 py-3 font-medium text-emerald-700">{r.quantity_required} {r.unit}</td>
                <td className="px-5 py-3 text-right">
                  <button
                    onClick={() => handleDelete(r.id)}
                    className="rounded p-1.5 text-slate-400 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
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
