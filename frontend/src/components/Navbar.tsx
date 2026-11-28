'use client'

import { Search, MessageSquare, List, Receipt, FlaskConical, Mic, PiggyBank } from 'lucide-react'
import { cn } from '@/lib/utils'

export type Tab = 'scan' | 'advisor' | 'lists' | 'receipts' | 'dashboard' | 'evals'

const TABS: { id: Tab; label: string; icon: React.ReactNode; badge?: string }[] = [
  { id: 'scan',      label: 'Scan & Compare', icon: <Search size={16} /> },
  { id: 'advisor',   label: 'Advisor',        icon: <MessageSquare size={16} /> },
  { id: 'lists',     label: 'Lists',          icon: <List size={16} /> },
  { id: 'receipts',  label: 'Receipts',       icon: <Receipt size={16} /> },
  { id: 'dashboard', label: 'Savings',        icon: <PiggyBank size={16} /> },
  { id: 'evals',     label: 'Eval Lab',       icon: <FlaskConical size={16} />, badge: '⚡' },
]

export default function Navbar({
  activeTab,
  onTabChange,
  onVoiceClick,
}: {
  activeTab: Tab
  onTabChange: (tab: Tab) => void
  onVoiceClick: () => void
}) {
  return (
    <header className="bg-brand-ivory border-b border-brand-stone/30 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 md:px-8 h-16 flex items-center justify-between gap-4">
        {/* Logo */}
        <div className="flex items-center gap-2.5 shrink-0">
          <div className="w-9 h-9 rounded-xl bg-brand-forest flex items-center justify-center text-brand-ivory font-black text-lg select-none">
            🌿
          </div>
          <div>
            <div className="font-extrabold text-brand-charcoal leading-none text-base tracking-tight">ShopWise</div>
            <div className="text-[10px] text-brand-muted font-medium leading-none mt-0.5">Shop Smarter. Live Better.</div>
          </div>
        </div>

        {/* Tab Navigation */}
        <nav className="hidden md:flex items-center gap-1 bg-brand-beige p-1 rounded-xl">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={cn(
                'flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-semibold transition-all',
                activeTab === tab.id
                  ? 'bg-brand-forest text-brand-ivory shadow-sm'
                  : 'text-brand-charcoal hover:bg-brand-stone/40'
              )}
            >
              {tab.icon}
              {tab.label}
              {tab.badge && (
                <span className="text-[10px] ml-0.5">{tab.badge}</span>
              )}
            </button>
          ))}
        </nav>

        {/* Voice + Avatar */}
        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={onVoiceClick}
            className="flex items-center gap-2 px-3 py-2 rounded-xl bg-brand-forest/10 hover:bg-brand-forest/20 text-brand-forest text-xs font-bold transition"
          >
            <Mic size={14} />
            <span className="hidden sm:inline">Voice</span>
          </button>
          <div className="w-8 h-8 rounded-full bg-brand-stone flex items-center justify-center text-xs font-bold text-brand-charcoal">
            JD
          </div>
        </div>
      </div>

      {/* Mobile nav */}
      <div className="md:hidden flex border-t border-brand-stone/30 overflow-x-auto">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            onClick={() => onTabChange(tab.id)}
            className={cn(
              'flex flex-col items-center gap-1 px-4 py-2 text-[10px] font-semibold flex-1 min-w-max transition-colors',
              activeTab === tab.id
                ? 'text-brand-forest border-b-2 border-brand-forest'
                : 'text-brand-muted'
            )}
          >
            {tab.icon}
            {tab.label}
          </button>
        ))}
      </div>
    </header>
  )
}
