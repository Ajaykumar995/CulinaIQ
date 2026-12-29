import { useState } from 'react'
import { Plus, Trash2, MapPin, Phone, Clock } from 'lucide-react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../components/Toast'

export default function RestaurantsPage() {
  const { restaurants, selectedRestaurantId, selectRestaurant, refreshRestaurants } = useAuth()
  const { showToast } = useToast()
  const [form, setForm] = useState({
    name: '',
    cuisine_type: 'Multi-Cuisine',
    location: '',
    phone: '',
    operating_hours: '10:00 AM - 11:00 PM',
  })
  const [saving, setSaving] = useState(false)

  const handleCreate = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const { data } = await api.post('/restaurants', form)
      await refreshRestaurants()
      selectRestaurant(data.id)
      setForm({ name: '', cuisine_type: 'Multi-Cuisine', location: '', phone: '', operating_hours: '10:00 AM - 11:00 PM' })
      showToast(`Created restaurant "${data.name}"`)
    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to create restaurant', 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete "${name}" and all its data?`)) return
    try {
      await api.delete(`/restaurants/${id}`)
      await refreshRestaurants()
      showToast(`Deleted "${name}"`)
    } catch (err) {
      showToast(err.response?.data?.detail || 'Delete failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Restaurants</h1>
        <p className="text-sm text-slate-500">Manage your restaurants and cloud kitchens with isolated data.</p>
      </div>

      <form onSubmit={handleCreate} className="rounded-xl border border-slate-200 bg-white p-5 space-y-4">
        <h2 className="text-sm font-semibold text-slate-900">Add New Restaurant</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          <input
            type="text"
            required
            placeholder="Restaurant Name *"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <input
            type="text"
            placeholder="Cuisine Type"
            value={form.cuisine_type}
            onChange={(e) => setForm({ ...form, cuisine_type: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <input
            type="text"
            placeholder="Location / City"
            value={form.location}
            onChange={(e) => setForm({ ...form, location: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <input
            type="text"
            placeholder="Phone"
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <input
            type="text"
            placeholder="Operating Hours"
            value={form.operating_hours}
            onChange={(e) => setForm({ ...form, operating_hours: e.target.value })}
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-emerald-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            <span>{saving ? 'Adding...' : 'Add Restaurant'}</span>
          </button>
        </div>
      </form>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {restaurants.map((r) => (
          <div
            key={r.id}
            className={`rounded-xl border p-5 bg-white transition ${
              r.id === selectedRestaurantId ? 'border-emerald-500 ring-1 ring-emerald-500/20' : 'border-slate-200'
            }`}
          >
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-semibold text-slate-900">{r.name}</h3>
                <span className="inline-block mt-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                  {r.cuisine_type}
                </span>
              </div>
              <div className="flex items-center gap-2">
                {r.id !== selectedRestaurantId && (
                  <button
                    onClick={() => selectRestaurant(r.id)}
                    className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Switch
                  </button>
                )}
                <button
                  onClick={() => handleDelete(r.id, r.name)}
                  className="rounded-lg p-1.5 text-slate-400 hover:text-red-600 hover:bg-red-50"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
            <div className="mt-4 space-y-1.5 text-xs text-slate-500">
              {r.location && (
                <div className="flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5" /> {r.location}
                </div>
              )}
              {r.phone && (
                <div className="flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5" /> {r.phone}
                </div>
              )}
              <div className="flex items-center gap-1.5">
                <Clock className="h-3.5 w-3.5" /> {r.operating_hours}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
