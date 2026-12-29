import { Loader2, Store } from 'lucide-react'
import { Link } from 'react-router-dom'

export function LoadingState({ text = 'Loading data...' }) {
  return (
    <div className="flex items-center justify-center py-20 text-slate-500 gap-2.5 text-sm">
      <Loader2 className="h-5 w-5 animate-spin text-emerald-600" />
      <span>{text}</span>
    </div>
  )
}

export function NoRestaurantState() {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-12 text-center">
      <Store className="h-10 w-10 text-slate-400 mx-auto" />
      <h3 className="mt-3 text-base font-semibold text-slate-900">No Restaurant Selected</h3>
      <p className="mt-1 text-sm text-slate-500">
        Create your first restaurant to manage menus, sales, inventory, and ML forecasts.
      </p>
      <Link
        to="/restaurants"
        className="mt-4 inline-flex items-center rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-700"
      >
        Go to Restaurants
      </Link>
    </div>
  )
}
