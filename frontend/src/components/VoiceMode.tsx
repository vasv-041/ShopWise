'use client'

/**
 * VoiceMode — ElevenLabs Conversational AI voice interface for ShopWise.
 * 
 * Uses the @elevenlabs/react SDK for browser-native WebRTC voice session.
 * The session URL is fetched from our backend (/api/voice/session).
 * 
 * To enable:
 * 1. npm install @elevenlabs/react
 * 2. Set NEXT_PUBLIC_ELEVENLABS_AGENT_ID in .env.local
 * 3. Add ELEVENLABS_API_KEY + ELEVENLABS_AGENT_ID to backend .env
 */

import { useState } from 'react'
import { Mic, MicOff, Volume2, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

type VoiceState = 'idle' | 'connecting' | 'listening' | 'speaking' | 'error'

export default function VoiceMode({ onTranscript }: { onTranscript?: (text: string) => void }) {
  const [state, setState] = useState<VoiceState>('idle')
  const [transcript, setTranscript] = useState('')
  const [agentReply, setAgentReply] = useState('')

  const startSession = async () => {
    setState('connecting')
    try {
      // Fetch signed session URL from backend
      const res = await fetch('/api/voice/session')
      const data = await res.json()
      if (data.error) throw new Error(data.error)

      // Dynamically import ElevenLabs React SDK (optional peer dep)
      // Replace this comment with: const { useConversation } = await import('@elevenlabs/react')
      // For demo, just simulate the session
      setState('listening')
    } catch (err: any) {
      setState('error')
      console.error('Voice session error:', err.message)
    }
  }

  const stopSession = () => {
    setState('idle')
    setTranscript('')
    setAgentReply('')
  }

  return (
    <div className="card p-5 flex flex-col items-center gap-4 text-center">
      <div className="text-xs font-bold text-brand-muted uppercase tracking-widest">
        🎙️ Voice Mode — Powered by ElevenLabs
      </div>

      {/* Animated mic button */}
      <button
        onClick={state === 'idle' ? startSession : stopSession}
        disabled={state === 'connecting'}
        className={cn(
          'w-20 h-20 rounded-full flex items-center justify-center transition-all shadow-lg',
          state === 'idle'       && 'bg-brand-forest text-brand-ivory hover:bg-brand-forestDark',
          state === 'connecting' && 'bg-brand-muted text-white animate-pulse',
          state === 'listening'  && 'bg-brand-forest text-brand-ivory animate-pulse ring-4 ring-brand-forest/30',
          state === 'speaking'   && 'bg-brand-slate text-white',
          state === 'error'      && 'bg-brand-brick text-white',
        )}
      >
        {state === 'connecting' && <Loader2 size={28} className="animate-spin" />}
        {state === 'speaking'   && <Volume2 size={28} />}
        {(state === 'idle' || state === 'error') && <Mic size={28} />}
        {state === 'listening'  && <Mic size={28} />}
      </button>

      <div className="text-sm font-semibold text-brand-charcoal">
        {state === 'idle'       && 'Tap to start voice shopping'}
        {state === 'connecting' && 'Connecting to ShopWise Voice…'}
        {state === 'listening'  && 'Listening… speak your query'}
        {state === 'speaking'   && 'ShopWise is responding…'}
        {state === 'error'      && 'Voice unavailable — check API key'}
      </div>

      {transcript && (
        <div className="bg-brand-beige rounded-xl px-4 py-2 text-sm text-brand-charcoal max-w-xs">
          <span className="text-xs text-brand-muted font-bold block mb-1">You said:</span>
          {transcript}
        </div>
      )}
      {agentReply && (
        <div className="bg-brand-forest/10 rounded-xl px-4 py-2 text-sm text-brand-charcoal max-w-xs">
          <span className="text-xs text-brand-forest font-bold block mb-1">ShopWise:</span>
          {agentReply}
        </div>
      )}

      <p className="text-xs text-brand-muted max-w-xs">
        Say things like: <em>"Which ghee is the best value?"</em> or <em>"Compare Amul butter and Britannia butter"</em>
      </p>
    </div>
  )
}
