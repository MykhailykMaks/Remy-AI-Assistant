import { useCallback } from 'react'
import type { TelegramWebApp } from '@/types'

/** Безопасное получение WebApp из window.Telegram */
const getTelegramWebApp = (): TelegramWebApp | null => {
  return window.Telegram?.WebApp ?? null
}

export const useTelegram = () => {
  const tg = getTelegramWebApp()

  const ready = useCallback(() => {
    tg?.ready()
    tg?.expand()
  }, [tg])

  const hapticImpact = useCallback(
    (style: 'light' | 'medium' | 'heavy' = 'medium') => {
      if (tg?.initData) tg.HapticFeedback?.impactOccurred(style)
    },
    [tg],
  )

  const hapticNotification = useCallback(
    (type: 'error' | 'success' | 'warning' = 'success') => {
      if (tg?.initData) tg.HapticFeedback?.notificationOccurred(type)
    },
    [tg],
  )

  const hapticSelection = useCallback(() => {
    if (tg?.initData) tg.HapticFeedback?.selectionChanged()
  }, [tg])

  const openLink = useCallback(
    (url: string) => {
      tg?.openLink(url)
    },
    [tg],
  )

  const openTelegramLink = useCallback(
    (url: string) => {
      tg?.openTelegramLink(url)
    },
    [tg],
  )

  const showAlert = useCallback(
    (message: string) => {
      tg?.showAlert(message)
    },
    [tg],
  )

  const initData = tg?.initData ?? ''
  const user = tg?.initDataUnsafe?.user
  const colorScheme = tg?.colorScheme ?? 'dark'
  const viewportHeight = tg?.viewportHeight ?? window.innerHeight
  const isAvailable = Boolean(tg)

  return {
    tg,
    isAvailable,
    initData,
    user,
    colorScheme,
    viewportHeight,
    ready,
    hapticImpact,
    hapticNotification,
    hapticSelection,
    openLink,
    openTelegramLink,
    showAlert,
  }
}
