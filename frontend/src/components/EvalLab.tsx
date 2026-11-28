'use client'

import { useState, useEffect } from 'react'
import { FlaskConical, Play, CheckCircle2, Clock, DollarSign, Zap, Loader2, TrendingDown } from 'lucide-react'
import { toast } from 'sonner'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { cn } from '@/lib/utils'

interface ModelSummary {
  accuracy_pct: number
  avg_latency_ms: number
  total_cost_usd: number
  cost_per_1k_tasks_usd: number
  tasks_passed: number
  tasks_total: number
  cost_observations?: number
  cost_savings_vs_baseline_pct?: number
}

interface EvalReport {
  run_id: string
  total_tasks: number
  models: string[]
  summary: Record<string, ModelSummary>
  execution_modes?: Record<string, number>
  cost_source?: string
}

const MODEL_COLORS: Record<string, string> = {
  'gpt-4o': '#B8574B',
  'claude-3-5-sonnet-20240620': '#64889A',
  'gemini-1.5-flash': '#71886A',
  'llama-3.1-8b-instruct': '#8C8982',
}

const MODEL_LABELS: Record<string, string> = {
  'gpt-4o': 'GPT-4o',
  'claude-3-5-sonnet-20240620': 'Claude 3.5',
  'gemini-1.5-flash': 'Gemini Flash',
  'llama-3.1-8b-instruct': 'Llama 3.1 8B',
}

export default function EvalLab() {
  const [selectedModels, setSelectedModels] = useState(['gpt-4o', 'gemini-1.5-flash'])
  const [loading, setLoading] = useState(false)
  const [runId, setRunId] = useState<string | null>(null)
  const [pollingId, setPollingId] = useState<NodeJS.Timeout | null>(null)
  const [report, setReport] = useState<EvalReport | null>(null)
  const [maxTasks, setMaxTasks] = useState(20)
  const [recentRuns, setRecentRuns] = useState<Array<{ id: string; name: string; models: string[]; summary: Record<string, ModelSummary>; created_at?: string }>>([])

  const ALL_MODELS = Object.keys(MODEL_LABELS)

  const fetchRecentRuns = async () => {
    try {
      const res = await fetch('/api/evals/runs')
      if (res.ok) {
        const runs = await res.json()
        if (Array.isArray(runs)) setRecentRuns(runs)
      }
    } catch {
      // ignore if backend not ready yet
    }
  }

  useEffect(() => {
    fetchRecentRuns()
  }, [])

  const toggleModel = (m: string) => {
    setSelectedModels((prev) =>
      prev.includes(m) ? (prev.length > 1 ? prev.filter((x) => x !== m) : prev) : [...prev, m]
    )
  }

  const startEval = async () => {
    setLoading(true)
    setReport(null)
    try {
      const res = await fetch('/api/evals/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'ShopWise Buildathon Run',
          models: selectedModels,
          max_tasks: maxTasks,
        }),
      })
      const data = await res.json()
      if (data.error) throw new Error(data.error)
      setRunId(data.run_id)
      toast.success(`Eval started! Run ID: ${data.run_id}`)

      // Poll for results
      const id = setInterval(async () => {
        const r = await fetch(`/api/evals/run/${data.run_id}`)
        const rData = await r.json()
        if (rData.status === 'complete') {
          setReport(rData.report || rData)
          setLoading(false)
          clearInterval(id)
          fetchRecentRuns()
          toast.success('Eval complete! 🎉')
        } else if (rData.status === 'failed') {
          toast.error('Eval run failed: ' + rData.error)
          setLoading(false)
          clearInterval(id)
        }
      }, 3000)
      setPollingId(id)
    } catch (err: any) {
      toast.error(err.message || 'Failed to start eval. Backend running?')
      setLoading(false)
    }
  }

  useEffect(() => () => { if (pollingId) clearInterval(pollingId) }, [pollingId])

  const accuracyData = report
    ? Object.entries(report.summary).map(([model, s]) => ({
        name: MODEL_LABELS[model] || model,
        accuracy: s.accuracy_pct,
        cost: s.cost_per_1k_tasks_usd,
        latency: s.avg_latency_ms,
        model,
      }))
    : []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="card p-6 border-brand-forest/30">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <FlaskConical size={18} className="text-brand-forest" />
              <span className="text-xs font-bold text-brand-muted uppercase tracking-widest">Nasiko Eval Suite · Buildathon Track</span>
              <span className="text-[10px] bg-brand-brick text-white px-2 py-0.5 rounded-full font-bold">COMPETITION</span>
            </div>
            <h2 className="text-2xl font-extrabold text-brand-charcoal">
              Is a Cheaper Model Good Enough for Shopping Intelligence?
            </h2>
            <p className="text-xs text-brand-muted mt-1 max-w-xl">
              Runs the available local benchmark tasks. Costs appear only when reported by the Nasiko Router; demo runs are labelled clearly.
            </p>
          </div>
        </div>

        {/* Config */}
        <div className="mt-5 flex flex-wrap gap-4 items-end">
          <div>
            <div className="text-xs font-bold text-brand-muted uppercase mb-2">Models to Test</div>
            <div className="flex flex-wrap gap-2">
              {ALL_MODELS.map((m) => (
                <button
                  key={m}
                  onClick={() => toggleModel(m)}
                  className={cn(
                    'px-3 py-1.5 rounded-xl text-xs font-bold border-2 transition',
                    selectedModels.includes(m)
                      ? 'border-brand-forest text-brand-forest bg-brand-forest/10'
                      : 'border-brand-stone text-brand-muted bg-transparent'
                  )}
                >
                  {MODEL_LABELS[m]}
                </button>
              ))}
            </div>
          </div>

          <div>
            <div className="text-xs font-bold text-brand-muted uppercase mb-2">Max Tasks</div>
            <select
              value={maxTasks}
              onChange={(e) => setMaxTasks(Number(e.target.value))}
              className="text-sm border border-brand-stone/50 bg-brand-beige rounded-lg px-3 py-1.5 text-brand-charcoal"
            >
              <option value={5}>5 (Quick test)</option>
              <option value={20}>20</option>
              <option value={50}>50</option>
              <option value={100}>100 (Full suite)</option>
            </select>
          </div>

          <button
            onClick={startEval}
            disabled={loading}
            className="btn-primary flex items-center gap-2"
          >
            {loading ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
            {loading ? `Running… (${runId || '...'})` : 'Run Benchmark'}
          </button>
        </div>
      </div>

      {/* Results */}
      {loading && !report && (
        <div className="card p-10 flex flex-col items-center gap-3 text-brand-muted">
          <Loader2 size={28} className="animate-spin text-brand-forest" />
          <div className="text-sm font-semibold">Running {maxTasks} tasks across {selectedModels.length} models…</div>
          <div className="text-xs font-mono text-brand-forest">{runId}</div>
        </div>
      )}

      {report && (
        <>
          <div className="card p-4 text-xs text-brand-muted">
            <strong>Run mode:</strong> {Object.entries(report.execution_modes || {}).map(([mode, count]) => `${mode} (${count})`).join(', ') || 'not reported'}.
            {' '}Cost source: {report.cost_source || 'not reported'}.
          </div>
          {/* Summary cards */}
          <div className={cn('grid gap-4', Object.keys(report.summary).length <= 2 ? 'md:grid-cols-2' : 'md:grid-cols-4')}>
            {Object.entries(report.summary).map(([model, s]) => (
              <div key={model} className={cn(
                'card p-4 relative',
                s.cost_savings_vs_baseline_pct && s.cost_savings_vs_baseline_pct > 50 && 'ring-2 ring-brand-forest'
              )}>
                {s.cost_savings_vs_baseline_pct && s.cost_savings_vs_baseline_pct > 50 && (
                  <div className="badge-best-value absolute -top-2.5 left-4">⭐ Recommended</div>
                )}
                <div className="flex items-center gap-2 mb-3">
                  <div
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: MODEL_COLORS[model] || '#8C8982' }}
                  />
                  <div className="font-bold text-sm text-brand-charcoal">{MODEL_LABELS[model] || model}</div>
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-brand-muted flex items-center gap-1"><CheckCircle2 size={10} /> Accuracy</span>
                    <span className={cn('font-extrabold text-sm', s.accuracy_pct >= 90 ? 'text-brand-forest' : s.accuracy_pct >= 75 ? 'text-brand-slate' : 'text-brand-brick')}>
                      {s.accuracy_pct}%
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-brand-muted flex items-center gap-1"><Clock size={10} /> Avg Latency</span>
                    <span className="font-semibold text-brand-charcoal">{s.avg_latency_ms?.toFixed(0)}ms</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-brand-muted flex items-center gap-1"><DollarSign size={10} /> Cost / 1K tasks</span>
                    <span className="font-semibold text-brand-charcoal">{s.cost_per_1k_tasks_usd == null ? 'Unavailable' : `$${s.cost_per_1k_tasks_usd.toFixed(4)}`}</span>
                  </div>
                  {s.cost_savings_vs_baseline_pct !== undefined && (
                    <div className="flex justify-between pt-1 border-t border-brand-stone/30">
                      <span className="text-brand-muted flex items-center gap-1"><TrendingDown size={10} /> Cost Savings</span>
                      <span className="font-extrabold text-brand-forest">{s.cost_savings_vs_baseline_pct}% cheaper</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Accuracy Chart */}
          <div className="card p-5">
            <div className="font-bold text-brand-charcoal mb-4">Accuracy Comparison</div>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={accuracyData} barCategoryGap="40%">
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#8C8982' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: '#8C8982' }} axisLine={false} tickLine={false} unit="%" />
                <Tooltip
                  formatter={(val: number) => [`${val}%`, 'Accuracy']}
                  contentStyle={{ background: '#F6F2EA', border: '1px solid #D6D3CC', borderRadius: 8, fontSize: 12 }}
                />
                <Bar dataKey="accuracy" radius={[6, 6, 0, 0]}>
                  {accuracyData.map((entry) => (
                    <Cell key={entry.model} fill={MODEL_COLORS[entry.model] || '#8C8982'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Conclusion */}
          <div className="card p-5 border-brand-forest/40 bg-brand-forest/5">
            <div className="text-xs font-bold text-brand-forest uppercase mb-2 flex items-center gap-1.5">
              <Zap size={12} /> Buildathon Conclusion
            </div>
            <div className="text-sm text-brand-charcoal leading-relaxed">
              {(() => {
                const models = Object.entries(report.summary)
                const baseline = models[0]
                const best = models.reduce((a, b) => ((a[1].cost_savings_vs_baseline_pct ?? 0) > (b[1].cost_savings_vs_baseline_pct ?? 0) ? a : b), baseline)
                if (!baseline || !Object.keys(report.execution_modes || {}).includes('nasiko_router')) return 'This run is exploratory. Configure NASIKO_LLM_ROUTER_URL and router model configurations to collect attributable Nasiko results before drawing a cost conclusion.'
                if (best[0] === baseline[0] || best[1].cost_savings_vs_baseline_pct == null) return 'Router-backed task results are available. Run at least two models with router-reported cost to compare quality and cost.'
                return `${MODEL_LABELS[best[0]] || best[0]} scored ${best[1].accuracy_pct}% (${best[1].tasks_passed}/${best[1].tasks_total} tasks); ${MODEL_LABELS[baseline[0]] || baseline[0]} scored ${baseline[1].accuracy_pct}%. Router-reported cost was ${best[1].cost_savings_vs_baseline_pct}% lower for this run. Treat this small benchmark as directional.`
              })()}
            </div>
          </div>
        </>
      )}

      {/* Historical runs */}
      <div className="card p-5 space-y-3">
        <div className="text-sm font-bold text-brand-charcoal">Recent Runs</div>
        {recentRuns.length > 0 ? (
          <div className="space-y-2">
            {recentRuns.slice(0, 5).map((r) => (
              <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 p-3 bg-brand-beige rounded-xl text-xs">
                <div>
                  <span className="font-bold text-brand-charcoal">{r.name}</span>
                  <span className="text-brand-muted ml-2 font-mono">({r.id})</span>
                </div>
                <div className="flex gap-3 text-brand-charcoal">
                  {Object.entries(r.summary || {}).map(([m, s]) => (
                    <span key={m} className="font-semibold">
                      {MODEL_LABELS[m] || m}: {s.accuracy_pct}%
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-xs text-brand-muted">No completed runs yet. Start a benchmark above.</div>
        )}
      </div>
    </div>
  )
}
