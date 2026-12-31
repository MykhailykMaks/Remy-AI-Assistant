import type { MouseEvent } from 'react'

export const REMY_BOT_URL = 'https://t.me/remyuabot'

export function openRemyChat(event: MouseEvent<HTMLAnchorElement>) {
  const webApp = window.Telegram?.WebApp
  if (webApp?.initData && webApp.openTelegramLink) {
    event.preventDefault()
    webApp.openTelegramLink(REMY_BOT_URL)
  }
}
