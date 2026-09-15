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
      tg?.HapticFeedback?.impactOccurred(style)
    },
    [tg],
  )

  const hapticNotification = useCallback(
    (type: 'error' | 'success' | 'warning' = 'success') => {
      tg?.HapticFeedback?.notificationOccurred(type)
    },
    [tg],
  )

  const hapticSelection = useCallback(() => {
    tg?.HapticFeedback?.selectionChanged()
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

  const addToHomeScreen = useCallback(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const tgAny = tg as any
    if (tgAny?.addToHomeScreen) {
      tgAny.addToHomeScreen()
    } else {
      tg?.showAlert('Ця функція поки недоступна у твоїй версії Telegram.')
    }
  }, [tg])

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
    addToHomeScreen,
  }
}
