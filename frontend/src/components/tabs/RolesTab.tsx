import React, { useState, useEffect } from 'react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { api } from '@/api/client'
import toast from 'react-hot-toast'
import { CheckCircle2 } from 'lucide-react'
import type { Character } from '@/types'

export const RolesTab: React.FC = () => {
  const { user, setUser } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()
  const [characters, setCharacters] = useState<Character[]>([])
  const [savingChar, setSavingChar] = useState<string | null>(null)

  useEffect(() => {
    api.getCharacters().then(setCharacters).catch(console.error)
  }, [])

  const handleSelectCharacter = async (slot: string) => {
    if (savingChar || user?.character_slot === slot) return
    hapticImpact('light')
    setSavingChar(slot)

    try {
      const updated = await api.updateCharacter(slot)
      setUser(updated)
      hapticNotification('success')
      toast.success('Персонаж змінено!')
    } catch {
      toast.error('Помилка')
    } finally {
      setSavingChar(null)
    }
  }

  return (
    <div className="px-4 pt-6 pb-2 space-y-5 animate-fade-in overflow-y-auto">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Ролі</h1>
        <p className="text-sm text-text-muted mt-0.5">Налаштування асистента</p>
      </div>

      {/* Character Selection */}
      <section>
        <h2 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
          Персонаж
        </h2>
        <div className="space-y-2">
          {characters.map((char) => {
            const isActive = user?.character_slot === char.slot
            const isLoading = savingChar === char.slot

            return (
              <button
                key={char.slot}
                id={`character-${char.slot}`}
                onClick={() => handleSelectCharacter(char.slot)}
                disabled={!!savingChar}
                className={`w-full text-left p-4 rounded-2xl border-2 transition-all duration-200
                            active:scale-[0.98]
                            ${isActive
                              ? 'border-accent bg-accent/5'
                              : 'border-border bg-bg-card hover:border-border/80'
                            }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-2xl">{char.emoji}</span>
                    <div>
                      <p className={`font-semibold ${isActive ? 'text-accent' : 'text-text-primary'}`}>
                        {char.default_name}
                      </p>
                      <p className="text-xs text-text-muted mt-0.5">
                        {char.description}
                      </p>
                    </div>
                  </div>
                  {isActive && !isLoading && (
                    <CheckCircle2 className="w-5 h-5 text-accent flex-shrink-0" />
                  )}
                  {isLoading && (
                    <div className="w-5 h-5 rounded-full border-2 border-accent border-t-transparent animate-spin flex-shrink-0" />
                  )}
                </div>
              </button>
            )
          })}
        </div>
      </section>

    </div>
  )
}
