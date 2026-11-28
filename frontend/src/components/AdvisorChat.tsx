'use client'

import { useState, useRef, useEffect } from 'react'
import { Send, Bot, User, Loader2 } from 'lucide-react'
import { cn, getSessionId } from '@/lib/utils'

interface Message {
  role: 'user' | 'assistant'
  content: string
  latency_ms?: number
}

const SUGGESTED = [
  'Which ghee gives me the best value under ₹600?',
  'Find a gluten-free breakfast option under ₹200',
  'Compare cooking oils for high-heat use',
  'What should I buy: Amul butter or Britannia butter?',
]

export default function AdvisorChat() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content: "Hi! I'm your ShopWise Advisor. Tell me what you're shopping for — budget, dietary needs, product type — and I'll find you the best value. 🌿",
    },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [model, setModel] = useState('gemini-1.5-flash')
  const [sessionId] = useState(() => getSessionId())
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (msg?: string) => {
    const text = msg || input.trim()
    if (!text || loading) return
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setLoading(true)

    try {
      const history = messages.slice(-12).map((m) => ({ role: m.role, content: m.content }))
      const res = await fetch('/api/chat/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: text, history, model }),
      })
      const data = await res.json()
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: data.reply || 'Sorry, I could not get a response.',
        latency_ms: data.latency_ms,
      }])
    } catch (err) {
      setMessages((prev) => [...prev, { role: 'assistant', content: '⚠ Connection error. Is the backend running?' }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card flex flex-col h-[calc(100vh-10rem)] max-h-[700px]">
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-brand-stone/30">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-xl bg-brand-forest flex items-center justify-center">
            <Bot size={16} className="text-brand-ivory" />
          </div>
          <div>
            <div className="font-bold text-sm text-brand-charcoal">ShopWise Advisor</div>
            <div className="text-[10px] text-brand-muted">Multi-turn memory · Value-first recommendations</div>
          </div>
        </div>
        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          className="text-xs border border-brand-stone/50 bg-brand-beige rounded-lg px-2 py-1 text-brand-charcoal"
        >
          <option value="gemini-1.5-flash">Gemini Flash</option>
          <option value="gpt-4o">GPT-4o</option>
          <option value="claude-3-5-sonnet-20240620">Claude 3.5</option>
          <option value="llama-3.1-8b-instruct">Llama 3.1</option>
        </select>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={cn('flex gap-3', m.role === 'user' ? 'flex-row-reverse' : '')}>
            <div className={cn(
              'w-7 h-7 rounded-full flex items-center justify-center shrink-0',
              m.role === 'assistant' ? 'bg-brand-forest text-brand-ivory' : 'bg-brand-slate text-white'
            )}>
              {m.role === 'assistant' ? <Bot size={14} /> : <User size={14} />}
            </div>
            <div className={cn(
              'max-w-sm md:max-w-md rounded-2xl px-4 py-2.5 text-sm leading-relaxed',
              m.role === 'assistant'
                ? 'bg-brand-beige text-brand-charcoal rounded-tl-sm'
                : 'bg-brand-forest text-brand-ivory rounded-tr-sm'
            )}>
              {m.content}
              {m.latency_ms && (
                <div className="text-[9px] mt-1 opacity-50 font-mono">{m.latency_ms.toFixed(0)}ms</div>
              )}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex gap-3">
            <div className="w-7 h-7 rounded-full bg-brand-forest text-brand-ivory flex items-center justify-center shrink-0">
              <Bot size={14} />
            </div>
            <div className="bg-brand-beige rounded-2xl rounded-tl-sm px-4 py-3">
              <Loader2 size={14} className="animate-spin text-brand-muted" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length <= 1 && (
        <div className="px-4 pb-2 flex flex-wrap gap-2">
          {SUGGESTED.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              className="text-xs px-3 py-1.5 rounded-full bg-brand-beige hover:bg-brand-stone/60 text-brand-charcoal transition"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="p-4 pt-2 border-t border-brand-stone/30 flex gap-2">
        <input
          className="input-search flex-1"
          placeholder="Ask about any product, budget, or dietary need…"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && send()}
        />
        <button onClick={() => send()} disabled={loading} className="btn-primary p-2.5 !px-3">
          {loading ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
        </button>
      </div>
    </div>
  )
}
