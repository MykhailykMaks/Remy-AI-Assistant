import axios from 'axios'

const BASE_URL = import.meta.env.PROD ? '' : import.meta.env.VITE_API_URL ?? ''
export const isDesignPreview = import.meta.env.DEV &&
  ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname) &&
  new URLSearchParams(window.location.search).get('preview') === 'design'

const AUDIO_EXTENSIONS: Record<string, string> = {
  'audio/webm': 'webm',
  'audio/mp4': 'm4a',
  'video/mp4': 'mp4',
  'audio/ogg': 'ogg',
  'audio/mpeg': 'mp3',
  'audio/wav': 'wav',
}

export const apiClient = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  timeout: 15_000,
  headers: { 
    'Content-Type': 'application/json',
    'Bypass-Tunnel-Reminder': 'true' // For localtunnel bypass
  },
})

// Auto-inject Telegram initData as Bearer token
apiClient.interceptors.request.use(async (config) => {
  if (isDesignPreview) {
    config.adapter = (await import('./designPreview')).designPreviewAdapter
    return config
  }
  const initData = window.Telegram?.WebApp?.initData

  if (initData) {
    config.headers.Authorization = `Bearer ${initData}`
  } else if (import.meta.env.DEV) {
    // Dev fallback — вставь свій telegram_id для тестування
    const devTgId = import.meta.env.VITE_DEV_TG_ID?.trim()
    if (devTgId && /^[1-9][0-9]*$/.test(devTgId)) config.headers.Authorization = `Bearer dev:${devTgId}`
  }

  return config
})

// ── API methods ───────────────────────────────────────────────────────────────

import type { User, Note, Reminder, Integration, Character } from '@/types'

export const api = {
  // Users
  getMe: () =>
    apiClient.get<User>('/users/me').then((r) => r.data),

  updateCharacter: (slot: string, customName?: string | null) =>
    apiClient
      .patch<User>('/users/me/character', { slot, custom_name: customName ?? null })
      .then((r) => r.data),

  getBalance: () =>
    apiClient.get<{ neuron_balance: number; plan: string }>('/users/me/balance').then((r) => r.data),

  getCharacters: () =>
    apiClient.get<Character[]>('/users/characters').then((r) => r.data),

  updateMe: (data: { byok_key?: string }) =>
    apiClient.patch<User>('/users/me', data).then((r) => r.data),

  // Chat
  sendMessage: (message: string) =>
    apiClient
      .post<{ reply: string; neurons_spent: number; complexity: string }>('/chat', { message }, { timeout: 60000 })
      .then((r) => r.data),

  sendVoiceMessage: (audioBlob: Blob) => {
    const formData = new FormData()
    const mediaType = audioBlob.type.split(';')[0].toLowerCase()
    const extension = AUDIO_EXTENSIONS[mediaType] ?? 'webm'
    formData.append('audio', audioBlob, `voice.${extension}`)
    
    // Let the browser set the Content-Type with the boundary for FormData.
    return apiClient
      .post<{ transcript: string; reply: string; neurons_spent: number; complexity: string }>(
        '/chat/voice',
        formData,
        {
          headers: {
            'Content-Type': undefined
          },
          // timeout can be longer for voice processing
          timeout: 60000,
        }
      )
      .then((r) => r.data)
  },

  // Notes
  getNotes: (limit = 50, offset = 0) =>
    apiClient.get<Note[]>('/notes', { params: { limit, offset } }).then((r) => r.data),

  createNote: (data: { content: string; title?: string; tags?: string[] }) =>
    apiClient.post<Note>('/notes', data).then((r) => r.data),

  updateNote: (id: string, data: { content?: string; title?: string; tags?: string[] }) =>
    apiClient.patch<Note>(`/notes/${id}`, data).then((r) => r.data),

  deleteNote: (id: string) => apiClient.delete(`/notes/${id}`),

  // Reminders
  getReminders: () =>
    apiClient.get<Reminder[]>('/reminders').then((r) => r.data),

  createReminder: (data: { text: string; remind_at: string }) =>
    apiClient.post<Reminder>('/reminders', data).then((r) => r.data),

  deleteReminder: (id: string) => apiClient.delete(`/reminders/${id}`),

  // Integrations
  getIntegrations: () =>
    apiClient.get<Integration[]>('/integrations').then((r) => r.data),

  updateIntegration: (
    providerId: string,
    data: { is_enabled: boolean; settings: Record<string, unknown> },
  ) => apiClient.put(`/integrations/${providerId}`, data).then((r) => r.data),
}
