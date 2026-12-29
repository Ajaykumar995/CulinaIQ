import { useEffect, useState } from 'react'
import api from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function SettingsPage() {
  const { user, activeRestaurant } = useAuth()
  const [metrics, setMetrics] = useState(null)

  useEffect(() => {
    api.get('/ml/metrics').then((res) => setMetrics(res.data)).catch(() => {})
  }, [])

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Settings</h1>
        <p className="text-sm text-slate-500">Account profile, active restaurant, and ML model diagnostics.</p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2 text-sm">
        <h2 className="font-semibold text-slate-900 mb-3">Account Profile</h2>
        <div><span className="text-slate-500">Name:</span> <strong>{user?.full_name}</strong></div>
        <div><span className="text-slate-500">Email:</span> <strong>{user?.email}</strong></div>
        <div><span className="text-slate-500">Role:</span> <strong className="capitalize">{user?.role}</strong></div>
      </div>

      {activeRestaurant && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2 text-sm">
          <h2 className="font-semibold text-slate-900 mb-3">Active Restaurant</h2>
          <div><span className="text-slate-500">Name:</span> <strong>{activeRestaurant.name}</strong></div>
          <div><span className="text-slate-500">Cuisine:</span> {activeRestaurant.cuisine_type}</div>
          <div><span className="text-slate-500">Location:</span> {activeRestaurant.location || '—'}</div>
          <div><span className="text-slate-500">Hours:</span> {activeRestaurant.operating_hours}</div>
        </div>
      )}

      {metrics && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 space-y-2 text-sm">
          <h2 className="font-semibold text-slate-900 mb-3">ML Model Metadata</h2>
          <div><span className="text-slate-500">Algorithm:</span> <strong>{metrics.model_type}</strong> ({metrics.model_version})</div>
          <div><span className="text-slate-500">Chronological Split:</span> {metrics.split_criterion}</div>
          <div><span className="text-slate-500">Evaluation MAE / RMSE:</span> {metrics.mae} / {metrics.rmse} daily portions</div>
          <div><span className="text-slate-500">Features:</span> <code className="text-xs bg-slate-100 px-1.5 py-0.5 rounded">{metrics.features.join(', ')}</code></div>
        </div>
      )}
    </div>
  )
}
