// Global TypeScript types for Remy Mini App

export type Plan = 'free' | 'plus' | 'pro' | 'premium' | 'byok'

export interface User {
  id: string
  telegram_id: number | null
  username: string | null
  full_name: string | null
  plan: Plan
  character_slot: string
  character_custom_name: string | null
  neuron_balance: number
  referral_code: string | null
  has_byok: boolean
}

export interface Character {
  slot: string
  default_name: string
  emoji: string
  description: string
  voice_id: string | null
}

export interface Note {
  id: string
  title: string | null
  content: string
  tags: string[]
  created_at: string
  updated_at: string
}

export interface Reminder {
  id: string
  text: string
  remind_at: string
  is_sent: boolean
  created_at: string
}

export interface IntegrationStatus {
  is_connected: boolean
  summary?: string
  error?: string | null
  data?: Record<string, unknown>
}

export interface Integration {
  provider_id: string
  display_name: string
  description: string
  icon: string
  is_premium_only: boolean
  default_settings: Record<string, unknown>
  is_enabled: boolean
  user_settings: Record<string, unknown>
  status: IntegrationStatus
}

// Telegram WebApp types (подмножество SDK)
export interface TelegramWebApp {
  initData: string
  initDataUnsafe: {
    user?: {
      id: number
      first_name: string
      last_name?: string
      username?: string
    }
    start_param?: string
  }
  version: string
  platform: string
  isVersionAtLeast?: (version: string) => boolean
  addToHomeScreen?: () => void
  checkHomeScreenStatus?: (callback: (status: string) => void) => void
  onEvent?: (event: string, callback: () => void) => void
  offEvent?: (event: string, callback: () => void) => void
  colorScheme: 'light' | 'dark'
  themeParams: {
    bg_color?: string
    text_color?: string
    hint_color?: string
    link_color?: string
    button_color?: string
    button_text_color?: string
    secondary_bg_color?: string
  }
  isExpanded: boolean
  viewportHeight: number
  viewportStableHeight: number
  ready: () => void
  expand: () => void
  close: () => void
  showAlert: (message: string) => void
  showConfirm: (message: string, callback: (confirmed: boolean) => void) => void
  openLink: (url: string) => void
  openTelegramLink: (url: string) => void
  HapticFeedback: {
    impactOccurred: (style: 'light' | 'medium' | 'heavy' | 'rigid' | 'soft') => void
    notificationOccurred: (type: 'error' | 'success' | 'warning') => void
    selectionChanged: () => void
  }
}

declare global {
  interface Window {
    Telegram: {
      WebApp: TelegramWebApp
    }
  }
}
