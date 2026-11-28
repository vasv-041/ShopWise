'use client'

import { useState } from 'react'
import { ConversationProvider, useConversation } from '@elevenlabs/react'
import { Mic, MicOff, Volume2, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

function VoiceConversation({ onTranscript }: { onTranscript?: (text: string) => void }) {
  const [transcript, setTranscript] = useState('')
  const [agentReply, setAgentReply] = useState('')
  const [error, setError] = useState('')
  const conversation = useConversation({
    onMessage: ({ message, source, role }) => {
      if (source === 'user' || role === 'user') {
        setTranscript(message)
        onTranscript?.(message)
      } else {
        setAgentReply(message)
      }
    },
    onError: (message) => setError(message || 'The voice session ended unexpectedly.'),
    onDisconnect: () => {
      // Keep the last transcript visible after a session ends.
    },
  })

  const startSession = async () => {
    setError('')
    setTranscript('')
    setAgentReply('')
    try {
      // Ask for microphone access from the user's click before connecting.
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      stream.getTracks().forEach((track) => track.stop())

      const response = await fetch('/api/voice/session')
      const data = await response.json()
      if (!response.ok || !data.signed_url) {
        throw new Error(data.detail || data.error || 'Voice service is not configured.')
      }
      conversation.startSession({ signedUrl: data.signed_url })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not start the voice session.')
    }
  }

  const connected = conversation.status === 'connected'
  const connecting = conversation.status === 'connecting'
  const state = connecting ? 'connecting' : connected ? (conversation.isSpeaking ? 'speaking' : 'listening') : 'idle'

  const stopSession = () => conversation.endSession()

  return (
    <div className="card p-5 flex flex-col items-center gap-4 text-center">
      <div className="text-xs font-bold text-brand-muted uppercase tracking-widest">
        🎙️ Voice Mode — Powered by ElevenLabs
      </div>

      <button
        onClick={connected || connecting ? stopSession : startSession}
        disabled={connecting}
        aria-label={connected ? 'End voice session' : 'Start voice session'}
        className={cn(
          'w-20 h-20 rounded-full flex items-center justify-center transition-all shadow-lg',
          state === 'idle' && 'bg-brand-forest text-brand-ivory hover:bg-brand-forestDark',
          state === 'connecting' && 'bg-brand-muted text-white animate-pulse',
          state === 'listening' && 'bg-brand-forest text-brand-ivory animate-pulse ring-4 ring-brand-forest/30',
          state === 'speaking' && 'bg-brand-slate text-white',
        )}
      >
        {connecting && <Loader2 size={28} className="animate-spin" />}
        {state === 'speaking' && <Volume2 size={28} />}
        {(state === 'idle' || state === 'listening') && <Mic size={28} />}
      </button>

      <div className="text-sm font-semibold text-brand-charcoal" aria-live="polite">
        {state === 'idle' && 'Tap to start voice shopping'}
        {state === 'connecting' && 'Connecting to ShopWise Voice…'}
        {state === 'listening' && 'Listening… speak your query'}
        {state === 'speaking' && 'ShopWise is responding…'}
      </div>

      {connected && (
        <button
          onClick={() => conversation.setMuted(!conversation.isMuted)}
          className="flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold text-brand-charcoal"
        >
          {conversation.isMuted ? <MicOff size={14} /> : <Mic size={14} />}
          {conversation.isMuted ? 'Unmute microphone' : 'Mute microphone'}
        </button>
      )}

      {error && <p role="alert" className="text-sm text-brand-brick max-w-xs">{error}</p>}
      {transcript && <div className="bg-brand-beige rounded-xl px-4 py-2 text-sm text-brand-charcoal max-w-xs"><span className="text-xs text-brand-muted font-bold block mb-1">You said:</span>{transcript}</div>}
      {agentReply && <div className="bg-brand-forest/10 rounded-xl px-4 py-2 text-sm text-brand-charcoal max-w-xs"><span className="text-xs text-brand-forest font-bold block mb-1">ShopWise:</span>{agentReply}</div>}

      <p className="text-xs text-brand-muted max-w-xs">
        Say things like: <em>"Which ghee is the best value?"</em> or <em>"Compare Amul butter and Britannia butter"</em>
      </p>
    </div>
  )
}

export default function VoiceMode({ onTranscript }: { onTranscript?: (text: string) => void }) {
  return (
    <ConversationProvider>
      <VoiceConversation onTranscript={onTranscript} />
    </ConversationProvider>
  )
}

