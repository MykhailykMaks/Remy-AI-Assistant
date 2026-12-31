import type { MouseEvent } from 'react'

const name = (import.meta.env.VITE_TELEGRAM_BOT_USERNAME || '').trim().replace(/^@/, '')
export const REMY_BOT_URL = /^[a-zA-Z0-9_]{5,32}$/.test(name) ? 'https://t.me/' + name : ''

export function openRemyChat(event: MouseEvent<HTMLAnchorElement>) {
  const webApp = window.Telegram?.WebApp
  if (REMY_BOT_URL && webApp?.initData && webApp.openTelegramLink) {
    event.preventDefault()
    webApp.openTelegramLink(REMY_BOT_URL)
  }
}
