'use client'

import { useState, useEffect } from 'react'
import { PiggyBank, Heart, Sliders, Trash2, CheckCircle2, Receipt, Scale, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { getSessionId, cn } from '@/lib/utils'

interface DashboardData {
  comparisons_count: number
  estimated_savings_inr: number
  receipts_count: number
  total_tracked_spend_inr: number
  preferences: {
    diet?: string[]
    budget_inr?: number
    brands?: string[]
    avoid?: string[]
  }
  favorites: Array<{
    id: string
    product: { name: string; brand?: string; price_inr?: number; unit_label?: string }
  }>
  recent_comparisons: Array<{
    id: string
    result: { best_value_product?: string; savings_vs_worst?: string; advisor_note?: string }
    created_at: string
  }>
}

const DIET_OPTIONS = ['Vegetarian', 'Vegan', 'Gluten-Free', 'Low Sugar', 'High Protein', 'Organic']

export default function SavingsDashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [savingPrefs, setSavingPrefs] = useState(false)

  const [diet, setDiet] = useState<string[]>([])
  const [budget, setBudget] = useState<string>('5000')
  const [brands, setBrands] = useState<string>('')
  const [avoid, setAvoid] = useState<string>('')

  const loadDashboard = async () => {
    setLoading(true)
    try {
      const sid = getSessionId()
      const res = await fetch(`/api/dashboard/${sid}`)
      const d = await res.json()
      setData(d)
      if (d.preferences) {
        setDiet(d.preferences.diet || [])
        if (d.preferences.budget_inr) setBudget(String(d.preferences.budget_inr))
        setBrands((d.preferences.brands || []).join(', '))
        setAvoid((d.preferences.avoid || []).join(', '))
      }
    } catch {
      toast.error('Could not load dashboard data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDashboard()
  }, [])

  const toggleDiet = (option: string) => {
    setDiet((prev) => (prev.includes(option) ? prev.filter((x) => x !== option) : [...prev, option]))
  }

  const savePreferences = async () => {
    setSavingPrefs(true)
    try {
      const sid = getSessionId()
      const res = await fetch('/api/dashboard/preferences', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sid,
          diet,
          budget_inr: budget ? Number(budget) : null,
          brands: brands.split(',').map((s) => s.trim()).filter(Boolean),
          avoid: avoid.split(',').map((s) => s.trim()).filter(Boolean),
        }),
      })
      if (!res.ok) throw new Error('Failed to save')
      toast.success('Preferences saved! Advisor Chat will now remember them.')
      loadDashboard()
    } catch {
      toast.error('Failed to save preferences')
    } finally {
      setSavingPrefs(false)
    }
  }

  const removeFavorite = async (favId: string) => {
    try {
      const sid = getSessionId()
      await fetch(`/api/dashboard/favorites/${sid}/${favId}`, { method: 'DELETE' })
      toast.success('Removed from favorites')
      loadDashboard()
    } catch {
      toast.error('Could not remove favorite')
    }
  }

  if (loading) {
    return (
      <div className="card p-12 flex items-center justify-center gap-3 text-brand-muted">
        <Loader2 size={24} className="animate-spin text-brand-forest" />
        <span className="text-sm font-semibold">Loading savings & preferences…</span>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card p-4">
          <div className="text-xs font-bold text-brand-muted uppercase flex items-center gap-1.5">
            <PiggyBank size={14} className="text-brand-forest" /> Est. Unit Savings
          </div>
          <div className="text-2xl font-extrabold text-brand-forest mt-1">
            ₹{data?.estimated_savings_inr?.toFixed(2) ?? '0.00'}
          </div>
          <div className="text-[11px] text-brand-muted">per 100g/mL across comparisons</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-bold text-brand-muted uppercase flex items-center gap-1.5">
            <Scale size={14} className="text-brand-slate" /> Comparisons
          </div>
          <div className="text-2xl font-extrabold text-brand-charcoal mt-1">{data?.comparisons_count ?? 0}</div>
          <div className="text-[11px] text-brand-muted">Products analyzed</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-bold text-brand-muted uppercase flex items-center gap-1.5">
            <Heart size={14} className="text-brand-brick" /> Favorites
          </div>
          <div className="text-2xl font-extrabold text-brand-charcoal mt-1">{data?.favorites?.length ?? 0}</div>
          <div className="text-[11px] text-brand-muted">Saved value picks</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-bold text-brand-muted uppercase flex items-center gap-1.5">
            <Receipt size={14} className="text-brand-forest" /> Tracked Spend
          </div>
          <div className="text-2xl font-extrabold text-brand-charcoal mt-1">
            ₹{data?.total_tracked_spend_inr?.toFixed(0) ?? '0'}
          </div>
          <div className="text-[11px] text-brand-muted">{data?.receipts_count ?? 0} receipts uploaded</div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {/* Preferences Memory */}
        <div className="card p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Sliders size={18} className="text-brand-forest" />
            <div>
              <h2 className="font-bold text-brand-charcoal">Shopping Preferences (Memory)</h2>
              <p className="text-xs text-brand-muted">Shared with the Advisor agent across sessions</p>
            </div>
          </div>

          <div>
            <div className="text-xs font-bold text-brand-muted uppercase mb-2">Dietary Preferences</div>
            <div className="flex flex-wrap gap-2">
              {DIET_OPTIONS.map((opt) => (
                <button
                  key={opt}
                  onClick={() => toggleDiet(opt)}
                  className={cn(
                    'px-3 py-1.5 rounded-full text-xs font-semibold transition',
                    diet.includes(opt)
                      ? 'bg-brand-forest text-brand-ivory'
                      : 'bg-brand-beige text-brand-charcoal hover:bg-brand-stone/60'
                  )}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            <div>
              <label className="text-xs font-bold text-brand-muted uppercase block mb-1">Monthly Budget (₹)</label>
              <input
                type="number"
                className="input-search py-2"
                value={budget}
                onChange={(e) => setBudget(e.target.value)}
                placeholder="5000"
              />
            </div>
            <div>
              <label className="text-xs font-bold text-brand-muted uppercase block mb-1">Preferred Brands</label>
              <input
                className="input-search py-2"
                value={brands}
                onChange={(e) => setBrands(e.target.value)}
                placeholder="Amul, Tata, Mother Dairy"
              />
            </div>
          </div>

          <div>
            <label className="text-xs font-bold text-brand-muted uppercase block mb-1">Ingredients to Avoid</label>
            <input
              className="input-search py-2"
              value={avoid}
              onChange={(e) => setAvoid(e.target.value)}
              placeholder="Palm oil, artificial sweeteners"
            />
          </div>

          <button onClick={savePreferences} disabled={savingPrefs} className="btn-primary w-full flex items-center justify-center gap-2">
            <CheckCircle2 size={14} />
            {savingPrefs ? 'Saving…' : 'Save Preferences'}
          </button>
        </div>

        {/* Favorites & Recent Activity */}
        <div className="space-y-6">
          <div className="card p-5 space-y-3">
            <h2 className="font-bold text-brand-charcoal flex items-center gap-2">
              <Heart size={16} className="text-brand-brick" /> Favorite Products
            </h2>
            {data?.favorites?.length ? (
              <div className="space-y-2">
                {data.favorites.map((fav) => (
                  <div key={fav.id} className="flex items-center justify-between p-3 bg-brand-beige rounded-xl text-sm">
                    <div>
                      <div className="font-semibold text-brand-charcoal">{fav.product.name}</div>
                      <div className="text-xs text-brand-muted">
                        {fav.product.brand || 'Brand'} {fav.product.unit_label ? `· ${fav.product.unit_label}` : ''}
                      </div>
                    </div>
                    <button onClick={() => removeFavorite(fav.id)} className="text-brand-muted hover:text-brand-brick transition">
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-brand-muted">No favorite products yet. Save items from Scan & Compare.</p>
            )}
          </div>

          <div className="card p-5 space-y-3">
            <h2 className="font-bold text-brand-charcoal">Recent Comparisons</h2>
            {data?.recent_comparisons?.length ? (
              <div className="space-y-2">
                {data.recent_comparisons.slice(0, 4).map((c) => (
                  <div key={c.id} className="p-3 bg-brand-beige rounded-xl text-xs space-y-1">
                    <div className="font-bold text-brand-forest">🏆 {c.result.best_value_product}</div>
                    <div className="text-brand-charcoal">{c.result.advisor_note}</div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-brand-muted">Run a product comparison to see your savings history.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
