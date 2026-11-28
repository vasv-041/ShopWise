'use client'

import { useState } from 'react'
import { X } from 'lucide-react'
import Navbar, { Tab } from '@/components/Navbar'
import ScanCompare from '@/components/ScanCompare'
import AdvisorChat from '@/components/AdvisorChat'
import ReceiptAnalytics from '@/components/ReceiptAnalytics'
import EvalLab from '@/components/EvalLab'
import ShoppingLists from '@/components/ShoppingLists'
import SavingsDashboard from '@/components/SavingsDashboard'
import VoiceMode from '@/components/VoiceMode'

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<Tab>('scan')
  const [voiceOpen, setVoiceOpen] = useState(false)

  return (
    <div className="min-h-screen bg-brand-beige">
      <Navbar activeTab={activeTab} onTabChange={setActiveTab} onVoiceClick={() => setVoiceOpen(true)} />

      <main className="max-w-7xl mx-auto px-4 md:px-8 py-6 space-y-6">
        {activeTab === 'scan'      && <ScanCompare />}
        {activeTab === 'advisor'   && <AdvisorChat />}
        {activeTab === 'lists'     && <ShoppingLists />}
        {activeTab === 'receipts'  && <ReceiptAnalytics />}
        {activeTab === 'dashboard' && <SavingsDashboard />}
        {activeTab === 'evals'     && <EvalLab />}
      </main>

      {voiceOpen && (
        <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="relative w-full max-w-sm">
            <button
              onClick={() => setVoiceOpen(false)}
              className="absolute top-3 right-3 z-10 p-1.5 rounded-full bg-brand-beige hover:bg-brand-stone text-brand-charcoal"
              aria-label="Close voice mode"
            >
              <X size={16} />
            </button>
            <VoiceMode />
          </div>
        </div>
      )}
    </div>
  )
}
