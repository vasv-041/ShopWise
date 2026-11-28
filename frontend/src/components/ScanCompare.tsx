'use client'

import { useState } from 'react'
import { Search, Camera, Loader2, Scale, Star, AlertTriangle, CheckCircle2, Heart } from 'lucide-react'
import { toast } from 'sonner'
import { cn, getSessionId } from '@/lib/utils'

interface Product {
  name: string
  brand: string
  weight_g?: number
  volume_ml?: number
  price_inr?: number
  category?: string
  ingredients?: string[]
}

interface ComparisonItem {
  name: string
  brand: string
  unit_price: number
  unit_label: string
  is_best_value: boolean
  shrinkflation_flag: boolean
  shrinkflation_detail?: string
  misleading_promo?: string | false
}

interface ComparisonResult {
  unit: string
  comparison: ComparisonItem[]
  best_value_product: string
  savings_vs_worst: string
  advisor_note: string
  _meta?: { model: string; latency_ms: number }
}

interface ReviewResult {
  product_name: string
  adjusted_rating: number
  authenticity_score: number
  genuine_positives: string[]
  genuine_complaints: string[]
  suspicious_review_ratio: number
  verdict: string
}

interface ApiResult {
  products: Product[]
  comparison: ComparisonResult
  reviews?: ReviewResult[]
}

const QUICK_QUERIES = [
  'Amul Butter 500g vs Mother Dairy Butter 500g',
  'Tata Salt 1kg vs Catch Salt 1kg',
  'Fortune Rice Bran Oil 1L vs Saffola Gold 1L',
  'Amul Pure Ghee 1L vs Mother Dairy Desi Ghee 500ml',
  'Quaker Oats 500g vs Saffola Oats 1kg',
]

export default function ScanCompare() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<ApiResult | null>(null)
  const [model, setModel] = useState('gemini-1.5-flash')

  const handleCompare = async (q?: string) => {
    const searchQuery = q || query
    if (!searchQuery.trim()) {
      toast.error('Enter two product names to compare')
      return
    }
    // Parse comma / "vs" separated
    const parts = searchQuery.split(/\s+vs\s+|,\s*/i).map((p) => p.trim()).filter(Boolean)
    if (parts.length < 2) {
      toast.error('Use "vs" to separate products (e.g. "Amul Butter vs Mother Dairy Butter")')
      return
    }

    setLoading(true)
    setResult(null)
    try {
      const res = await fetch('/api/compare/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ queries: parts, include_reviews: true, model, session_id: getSessionId() }),
      })
      const data = await res.json()
      if (data.error) throw new Error(data.error)
      setResult(data)
      toast.success('Comparison complete!')
    } catch (err: any) {
      toast.error(err.message || 'Comparison failed. Check the backend is running.')
    } finally {
      setLoading(false)
    }
  }

  const saveFavorite = async (item: ComparisonItem, product?: Product) => {
    try {
      const res = await fetch('/api/dashboard/favorites', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: getSessionId(),
          product: {
            name: item.name,
            brand: item.brand,
            price_inr: product?.price_inr,
            unit_label: item.unit_label,
          },
        }),
      })
      if (!res.ok) throw new Error('Failed to save')
      toast.success(`Saved "${item.name}" to favorites`)
    } catch {
      toast.error('Could not save favorite')
    }
  }

  const handleQrOrPackUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    const cleanName = file.name.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ')
    const suggested = query ? `${query} vs ${cleanName}` : `${cleanName} vs Amul ${cleanName}`
    setQuery(suggested)
    toast.info(`Loaded "${cleanName}" — click Compare to analyze`)
  }

  return (
    <div className="space-y-6">
      {/* Search + Input Section */}
      <div className="card p-6">
        <div className="text-center space-y-3 mb-6">
          <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-widest text-brand-forest bg-brand-forest/10 px-3 py-1 rounded-full">
            🛒 Zero-Catalog Intelligence
          </span>
          <h1 className="text-3xl font-extrabold text-brand-charcoal">
            Compare Any Products — Instantly
          </h1>
          <p className="text-sm text-brand-muted max-w-xl mx-auto">
            Scan a barcode, upload a pack photo, or type product names. Our AI agents compute unit prices, screen reviews, and pick the best value.
          </p>
        </div>

        {/* Search bar */}
        <div className="flex flex-col sm:flex-row gap-2 max-w-3xl mx-auto">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-3.5 text-brand-muted" size={16} />
            <input
              className="input-search pl-9"
              placeholder='e.g. "Amul Ghee 1L vs Mother Dairy Ghee 500ml"'
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleCompare()}
            />
          </div>
          <div className="flex gap-2">
            <label className="btn-secondary text-xs cursor-pointer flex items-center gap-1.5" title="Upload product QR or pack image">
              <Camera size={14} />
              <span className="hidden md:inline">QR/Pack</span>
              <input type="file" accept="image/*,.txt" className="hidden" onChange={handleQrOrPackUpload} />
            </label>
            <select
              value={model}
              onChange={(e) => setModel(e.target.value)}
              className="btn-secondary text-xs cursor-pointer"
            >
              <option value="gemini-1.5-flash">Gemini Flash ⚡</option>
              <option value="gpt-4o">GPT-4o</option>
              <option value="claude-3-5-sonnet-20240620">Claude 3.5</option>
              <option value="llama-3.1-8b-instruct">Llama 3.1 8B</option>
            </select>
            <button onClick={() => handleCompare()} disabled={loading} className="btn-primary flex items-center gap-2 whitespace-nowrap">
              {loading ? <Loader2 size={14} className="animate-spin" /> : <Scale size={14} />}
              {loading ? 'Analyzing…' : 'Compare'}
            </button>
          </div>
        </div>

        {/* Quick queries */}
        <div className="flex flex-wrap gap-2 justify-center mt-4">
          {QUICK_QUERIES.map((q) => (
            <button
              key={q}
              onClick={() => { setQuery(q); handleCompare(q) }}
              className="text-xs px-3 py-1.5 rounded-full bg-brand-beige hover:bg-brand-stone/60 text-brand-charcoal transition"
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Results */}
      {loading && (
        <div className="card p-12 flex flex-col items-center gap-4 text-brand-muted">
          <Loader2 size={32} className="animate-spin text-brand-forest" />
          <div className="text-sm font-semibold">Agents working: Discovering products → Normalizing unit prices → Screening reviews…</div>
          <div className="text-xs">Model: <span className="font-mono text-brand-forest">{model}</span></div>
        </div>
      )}

      {result && !loading && (
        <>
          {/* Advisor note */}
          {result.comparison?.advisor_note && (
            <div className="card p-4 flex items-start gap-3 border-brand-forest/30">
              <CheckCircle2 size={18} className="text-brand-forest mt-0.5 shrink-0" />
              <div>
                <div className="text-xs font-bold text-brand-forest uppercase tracking-wide mb-1">ShopWise Verdict</div>
                <div className="text-sm font-medium text-brand-charcoal">{result.comparison.advisor_note}</div>
                {result.comparison.savings_vs_worst && (
                  <div className="text-xs text-brand-muted mt-1">Savings: {result.comparison.savings_vs_worst}</div>
                )}
                {result.comparison._meta && (
                  <div className="text-[10px] text-brand-muted mt-1 font-mono">
                    via {result.comparison._meta.model} • {result.comparison._meta.latency_ms?.toFixed(0)}ms
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Product comparison cards */}
          <div className={cn('grid gap-5', result.comparison?.comparison?.length === 2 ? 'md:grid-cols-2' : 'md:grid-cols-3')}>
            {result.comparison?.comparison?.map((item, i) => {
              const review = result.reviews?.[i]
              return (
                <div
                  key={i}
                  className={cn(
                    'card p-5 relative',
                    item.is_best_value && 'ring-2 ring-brand-forest'
                  )}
                >
                  {item.is_best_value && (
                    <div className="badge-best-value absolute top-4 right-4">🏆 Best Value</div>
                  )}
                  {item.shrinkflation_flag && (
                    <div className="badge-offer absolute top-4 right-4 flex items-center gap-1">
                      <AlertTriangle size={10} /> Shrinkflation
                    </div>
                  )}

                  <div className="flex items-start gap-3 mb-4">
                    <div className="w-16 h-16 rounded-xl bg-brand-beige flex items-center justify-center text-3xl shrink-0">
                      {getCategoryEmoji(result.products?.[i]?.category)}
                    </div>
                    <div className="min-w-0">
                      <div className="text-[11px] font-bold text-brand-muted uppercase tracking-wide">{item.brand}</div>
                      <div className="font-bold text-brand-charcoal leading-snug">{item.name}</div>
                      {result.products?.[i] && (
                        <div className="text-xs text-brand-muted mt-0.5">
                          {result.products[i].weight_g ? `${result.products[i].weight_g}g` : ''}
                          {result.products[i].volume_ml ? `${result.products[i].volume_ml}mL` : ''}
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="flex items-baseline gap-2 mb-4">
                    <span className="text-2xl font-extrabold text-brand-charcoal">
                      ₹{result.products?.[i]?.price_inr ?? '—'}
                    </span>
                    <span className={cn(
                      'text-xs font-bold px-2 py-0.5 rounded-full',
                      item.is_best_value ? 'bg-brand-forest/15 text-brand-forest' : 'bg-brand-brick/10 text-brand-brick'
                    )}>
                      {item.unit_label}
                    </span>
                  </div>

                  <div className="space-y-2 text-xs border-t border-brand-stone/30 pt-3">
                    {review && (
                      <>
                        <div className="flex justify-between">
                          <span className="text-brand-muted">Adjusted Rating</span>
                          <span className="font-semibold flex items-center gap-1">
                            <Star size={10} className="fill-amber-400 stroke-amber-400" />
                            {review.adjusted_rating} / 5
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-brand-muted">Review Authenticity</span>
                          <span className={cn('font-semibold', review.authenticity_score >= 75 ? 'text-brand-forest' : 'text-brand-brick')}>
                            {review.authenticity_score}%
                          </span>
                        </div>
                      </>
                    )}

                    {item.misleading_promo && (
                      <div className="p-2 bg-brand-brick/10 rounded-lg text-brand-brick flex gap-1.5">
                        <AlertTriangle size={12} className="mt-0.5 shrink-0" />
                        {item.misleading_promo}
                      </div>
                    )}

                    {review?.genuine_complaints?.[0] && (
                      <div className="text-brand-muted italic">⚠ {review.genuine_complaints[0]}</div>
                    )}
                    {review?.genuine_positives?.[0] && (
                      <div className="text-brand-forest">✓ {review.genuine_positives[0]}</div>
                    )}
                    <div className="pt-2 flex justify-end">
                      <button
                        onClick={() => saveFavorite(item, result.products?.[i])}
                        className="text-xs font-semibold text-brand-muted hover:text-brand-brick flex items-center gap-1 transition"
                      >
                        <Heart size={12} /> Save Favorite
                      </button>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}

function getCategoryEmoji(category?: string): string {
  const map: Record<string, string> = {
    Dairy: '🥛', Oils: '🛢️', Grains: '🌾', Spices: '🌶️',
    Snacks: '🍿', Beverages: '☕', Vegetables: '🥦', Other: '🛒',
  }
  return map[category || 'Other'] ?? '🛒'
}
