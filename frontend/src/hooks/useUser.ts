import { useEffect } from 'react'
import { api } from '@/api/client'
import { useAppStore } from '@/store/useAppStore'
import type { User } from '@/types'
import toast from 'react-hot-toast'

// Демо-юзер — тільки для fallback коли бекенд справді недоступний
const DEMO_USER: User = {
  id: 'demo',
  telegram_id: null,
  username: null,
  full_name: 'Demo',
  plan: 'free',
  character_slot: 'itasist',
  character_custom_name: null,
  neuron_balance: 100,
  referral_code: 'DEMO1234',
  has_byok: false,
}

export const useUser = () => {
  const { user, setUser, setNotes, setReminders, setIntegrations, isLoading, setIsLoading } =
    useAppStore()

  useEffect(() => {
    // Якщо юзер вже завантажений, не робимо запит знову
    if (useAppStore.getState().user) return;
    
    const loadData = async () => {
      setIsLoading(true)
      try {
        const [userData, notes, reminders, integrations] = await Promise.all([
          api.getMe(),
          api.getNotes(),
          api.getReminders(),
          api.getIntegrations(),
        ])
        setUser(userData)
        setNotes(notes)
        setReminders(reminders)
        setIntegrations(integrations)
      } catch (err) {
        console.warn('Backend unavailable, using demo mode:', err)
        // Fallback — показуємо демо тільки якщо бекенд справді не відповідає
        setUser(DEMO_USER)
        setNotes([])
        setReminders([])
        setIntegrations([])
        toast('⚡ Демо-режим — бекенд недоступний', {
          duration: 4000,
          style: {
            background: '#1a1730',
            color: '#f1eeff',
            border: '1px solid rgba(157,78,221,0.3)',
            borderRadius: '16px',
            fontSize: '13px',
          },
        })
      } finally {
        setIsLoading(false)
      }
    }

    loadData()
  }, [setUser, setNotes, setReminders, setIntegrations, setIsLoading])

  const refreshUser = async () => {
    try {
      const userData = await api.getMe()
      setUser(userData)
    } catch {
      // silently ignore in demo mode
    }
  }

  const updateCharacter = async (slot: string, customName?: string | null) => {
    try {
      const updated = await api.updateCharacter(slot, customName)
      setUser(updated)
      return updated
    } catch (err) {
      console.error('Failed to update character:', err)
      throw err
    }
  }

  return { user, isLoading, refreshUser, updateCharacter }
}
