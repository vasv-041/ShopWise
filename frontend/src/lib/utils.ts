import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function getSessionId(): string {
  if (typeof window === 'undefined') return 'shopwise-default'
  let id = localStorage.getItem('shopwise_session_id')
  if (!id) {
    id = 'shopwise-' + crypto.randomUUID().slice(0, 8)
    localStorage.setItem('shopwise_session_id', id)
  }
  return id
}
