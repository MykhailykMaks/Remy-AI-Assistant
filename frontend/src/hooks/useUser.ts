import { useCallback, useEffect, useState } from 'react'
import { isAxiosError } from 'axios'
import { api } from '@/api/client'
import { useAppStore } from '@/store/useAppStore'
import toast from 'react-hot-toast'

export const useUser = () => {
  const user = useAppStore((state) => state.user)
  const [isLoading, setIsLoading] = useState(() => !useAppStore.getState().user)
  const [connectionError, setConnectionError] = useState<string | null>(null)

  const loadUser = useCallback(async () => {
    setIsLoading(true)
    setConnectionError(null)
    const { setUser, setNotes, setReminders, setIntegrations } = useAppStore.getState()

    try {
      const profile = await api.getMe()
      setUser(profile)

      // A slow provider must not delay the microphone or overwrite fresher data.
      const initial = useAppStore.getState()
      const failed = () => toast.error('Частина даних не завантажилась.', { id: 'profile-data' })
      void api.getNotes().then((notes) => {
        if (useAppStore.getState().notes === initial.notes) setNotes(notes)
      }, failed)
      void api.getReminders().then((reminders) => {
        if (useAppStore.getState().reminders === initial.reminders) setReminders(reminders)
      }, failed)
      void api.getIntegrations().then((integrations) => {
        if (useAppStore.getState().integrations === initial.integrations) setIntegrations(integrations)
      }, failed)
    } catch (error) {
      const status = isAxiosError(error) ? error.response?.status : undefined
      setConnectionError(status === 401 || status === 403
        ? 'Відкрий Remy заново з чату в Telegram, щоб увійти.'
        : 'Зараз немає зв’язку з Remy. Спробуй підключитися ще раз.')
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!useAppStore.getState().user) void loadUser()
  }, [loadUser])

  const refreshUser = useCallback(async () => {
    const previous = useAppStore.getState().user
    const [profile, notes] = await Promise.allSettled([api.getMe(), api.getNotes()])
    const state = useAppStore.getState()
    // Keep the last known data when the connection drops.
    if (profile.status === 'fulfilled' && state.user === previous) state.setUser(profile.value)
    if (notes.status === 'fulfilled') state.setNotes(notes.value)
  }, [])

  const updateCharacter = useCallback(async (slot: string, customName?: string | null) => {
    const updated = await api.updateCharacter(slot, customName)
    useAppStore.getState().setUser(updated)
    return updated
  }, [])

  return { user, isLoading, connectionError, loadUser, refreshUser, updateCharacter }
}
