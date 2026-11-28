'use client'

import { useState } from 'react'
import { Upload, Receipt, TrendingUp, TrendingDown, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { cn, getSessionId } from '@/lib/utils'

interface ParsedItem {
  name: string
  qty: number
  unit: string
  unit_price: number
  total_price: number
  category: string
}

interface ParsedReceipt {
  store_name: string
  date: string
  items: ParsedItem[]
  grand_total: number
  discounts_total: number
}

interface MonthComparison {
  total_this_month: number
  total_last_month: number
  total_delta: number
  total_delta_pct: number
  items_got_pricier: Array<{ name: string; prev_unit_price: number; curr_unit_price: number; delta_pct: number }>
  items_got_cheaper: Array<{ name: string; prev_unit_price: number; curr_unit_price: number; delta_pct: number }>
}

const DEMO_SESSION = 'demo-session-001'

export default function ReceiptAnalytics() {
  const [loading, setLoading] = useState(false)
  const [receipt, setReceipt] = useState<ParsedReceipt | null>(null)
  const [comparison, setComparison] = useState<MonthComparison | null>(null)
  const [model, setModel] = useState('gemini-1.5-flash')

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setLoading(true)
    setReceipt(null)
    setComparison(null)

    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('session_id', getSessionId())
      formData.append('model', model)

      const res = await fetch('/api/receipt/upload', { method: 'POST', body: formData })
      const data = await res.json()

      if (data.error) throw new Error(data.error)
      setReceipt(data.parsed)
      setComparison(data.month_comparison)
      toast.success('Receipt parsed successfully!')
    } catch (err: any) {
      toast.error(err.message || 'Failed to parse receipt. Backend running?')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Upload area */}
      <div className="card p-6">
        <div className="text-center space-y-3 mb-6">
          <h2 className="text-2xl font-extrabold text-brand-charcoal">Receipt Intelligence</h2>
          <p className="text-sm text-brand-muted max-w-lg mx-auto">
            Upload your grocery bill (photo or PDF). Our AI extracts every line item and compares with your previous month's spend.
          </p>
        </div>

        <div className="max-w-sm mx-auto">
          <label className={cn(
            'flex flex-col items-center gap-3 p-8 border-2 border-dashed border-brand-stone rounded-2xl cursor-pointer transition',
            'hover:border-brand-forest hover:bg-brand-forest/5'
          )}>
            {loading ? <Loader2 size={32} className="text-brand-forest animate-spin" /> : <Upload size={32} className="text-brand-muted" />}
            <div className="text-sm font-semibold text-brand-charcoal">
              {loading ? 'Parsing with AI…' : 'Upload receipt (JPG, PNG, PDF, TXT)'}
            </div>
            <div className="text-xs text-brand-muted">Or drop your bill here</div>
            <input type="file" className="hidden" accept="image/*,.pdf,.txt" onChange={handleFileUpload} disabled={loading} />
          </label>

          <div className="mt-3 flex gap-2 justify-center">
            <select value={model} onChange={(e) => setModel(e.target.value)} className="text-xs border border-brand-stone/50 bg-brand-beige rounded-lg px-2 py-1 text-brand-charcoal">
              <option value="gemini-1.5-flash">Gemini Flash ⚡</option>
              <option value="gpt-4o">GPT-4o</option>
              <option value="claude-3-5-sonnet-20240620">Claude 3.5</option>
            </select>
          </div>
        </div>
      </div>

      {/* Parsed Receipt */}
      {receipt && (
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Receipt size={18} className="text-brand-forest" />
              <div>
                <div className="font-bold text-brand-charcoal">{receipt.store_name || 'Store'}</div>
                <div className="text-xs text-brand-muted">{receipt.date || 'Date not found'}</div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-xl font-extrabold text-brand-charcoal">₹{receipt.grand_total?.toFixed(2)}</div>
              <div className="text-xs text-brand-muted">{receipt.items?.length} items</div>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-brand-beige text-brand-muted uppercase text-[10px]">
                <tr>
                  <th className="p-2 rounded-l-lg">Item</th>
                  <th className="p-2">Qty</th>
                  <th className="p-2">Unit Price</th>
                  <th className="p-2 rounded-r-lg text-right">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand-stone/20">
                {receipt.items?.map((item, i) => (
                  <tr key={i}>
                    <td className="p-2 font-medium text-brand-charcoal">{item.name}</td>
                    <td className="p-2 text-brand-muted">{item.qty} {item.unit}</td>
                    <td className="p-2 text-brand-muted">₹{item.unit_price?.toFixed(2)}</td>
                    <td className="p-2 text-right font-semibold text-brand-charcoal">₹{item.total_price?.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Month Comparison */}
      {comparison && (
        <div className="card p-5 space-y-4">
          <h3 className="font-bold text-brand-charcoal flex items-center gap-2">
            <TrendingUp size={16} className="text-brand-slate" />
            Month-over-Month Analysis
          </h3>

          <div className="grid grid-cols-3 gap-4">
            <div className="text-center p-3 bg-brand-beige rounded-xl">
              <div className="text-xs text-brand-muted">This Month</div>
              <div className="text-xl font-extrabold text-brand-charcoal">₹{comparison.total_this_month?.toFixed(0)}</div>
            </div>
            <div className="text-center p-3 bg-brand-beige rounded-xl">
              <div className="text-xs text-brand-muted">Last Month</div>
              <div className="text-xl font-extrabold text-brand-charcoal">₹{comparison.total_last_month?.toFixed(0)}</div>
            </div>
            <div className={cn('text-center p-3 rounded-xl', comparison.total_delta > 0 ? 'bg-brand-brick/10' : 'bg-brand-forest/10')}>
              <div className="text-xs text-brand-muted">Change</div>
              <div className={cn('text-xl font-extrabold', comparison.total_delta > 0 ? 'text-brand-brick' : 'text-brand-forest')}>
                {comparison.total_delta > 0 ? '+' : ''}₹{comparison.total_delta?.toFixed(0)}
                <span className="text-sm ml-1">({comparison.total_delta_pct > 0 ? '+' : ''}{comparison.total_delta_pct}%)</span>
              </div>
            </div>
          </div>

          {comparison.items_got_pricier?.length > 0 && (
            <div>
              <div className="text-xs font-bold text-brand-brick uppercase mb-2 flex items-center gap-1">
                <TrendingUp size={12} /> Got Pricier
              </div>
              <div className="space-y-1">
                {comparison.items_got_pricier.slice(0, 5).map((item, i) => (
                  <div key={i} className="flex justify-between text-xs p-2 bg-brand-brick/5 rounded-lg">
                    <span className="text-brand-charcoal font-medium">{item.name}</span>
                    <span className="text-brand-brick font-bold">+{item.delta_pct}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {comparison.items_got_cheaper?.length > 0 && (
            <div>
              <div className="text-xs font-bold text-brand-forest uppercase mb-2 flex items-center gap-1">
                <TrendingDown size={12} /> Got Cheaper
              </div>
              <div className="space-y-1">
                {comparison.items_got_cheaper.slice(0, 5).map((item, i) => (
                  <div key={i} className="flex justify-between text-xs p-2 bg-brand-forest/5 rounded-lg">
                    <span className="text-brand-charcoal font-medium">{item.name}</span>
                    <span className="text-brand-forest font-bold">{item.delta_pct}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
