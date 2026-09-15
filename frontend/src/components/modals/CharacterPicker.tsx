import React, { useState } from 'react'
import { X, Check } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { api } from '@/api/client'
import toast from 'react-hot-toast'

interface CharacterPickerProps {
  onClose: () => void
}

const CHARACTERS = [
  {
    slot: 'itasist',
    emoji: '🤖',
    name: 'Техно',
    description: 'Укр + IT-сленг. Швидкий, іронічний, свій в дошку.',
    example: '"ну типу зроблю тобі нотатку, підожди секунду"',
    color: 'from-accent/20 to-accent-dim/20',
    border: 'border-accent-glow/30',
    tag: 'Рекомендовано',
  },
  {
    slot: 'official',
    emoji: '🎩',
    name: 'Офіційний',
    description: 'Чиста літературна українська. Структурований та точний.',
    example: '"Ваш запит оброблено. Нагадування встановлено на 09:00."',
    color: 'from-blue-500/20 to-cyan-500/20',
    border: 'border-blue-500/30',
    tag: null,
  },
  {
    slot: 'surzhyk',
    emoji: '😎',
    name: 'Суржик',
    description: 'Мікс укр/рос/інш. Теплий і простий, як сусід.',
    example: '"та щоб ти знав, зроблю зараз, не парься"',
    color: 'from-warning/20 to-orange-500/20',
    border: 'border-warning/30',
    tag: null,
  },
]

export const CharacterPicker: React.FC<CharacterPickerProps> = ({ onClose }) => {
  const { user, setUser } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()

  const currentSlot = user?.character_slot || 'itasist'
  const [selectedSlot, setSelectedSlot] = useState(currentSlot)
  const [customName, setCustomName] = useState(user?.character_custom_name || '')
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    if (!user) return
    setSaving(true)
    hapticImpact('medium')

    try {
      const updated = await api.updateCharacter(selectedSlot, customName.trim() || null)
      setUser(updated)
      hapticNotification('success')
      toast.success('Персонаж збережено!')
      onClose()
    } catch {
      // Оффлайн: оновлюємо локально
      setUser({ ...user!, character_slot: selectedSlot, character_custom_name: customName.trim() || null })
      hapticNotification('success')
      toast.success('Збережено локально')
      onClose()
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center p-3 bg-black/70 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-md bg-bg-secondary border border-border rounded-3xl overflow-hidden shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between px-6 pt-6 pb-4">
          <h2 className="text-lg font-bold text-text-primary">Вибір персонажа</h2>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-border flex items-center justify-center hover:bg-text-muted/20 transition-colors"
          >
            <X className="w-4 h-4 text-text-primary" />
          </button>
        </div>

        {/* Character cards */}
        <div className="px-4 space-y-3 max-h-[50vh] overflow-y-auto pb-4">
          {CHARACTERS.map((char) => {
            const isSelected = selectedSlot === char.slot
            return (
              <button
                key={char.slot}
                onClick={() => { hapticImpact('light'); setSelectedSlot(char.slot) }}
                className={`w-full text-left rounded-2xl p-4 border transition-all duration-200
                  bg-gradient-to-br ${char.color}
                  ${isSelected ? `${char.border} shadow-sm scale-[1.01]` : 'border-border'}
                `}
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex gap-3 flex-1">
                    <span className="text-2xl">{char.emoji}</span>
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="font-bold text-text-primary text-sm">{char.name}</p>
                        {char.tag && (
                          <span className="text-[10px] bg-accent-glow/20 text-accent border border-accent/30 rounded-full px-2 py-0.5">
                            {char.tag}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-text-secondary mt-0.5">{char.description}</p>
                      <p className="text-xs text-text-muted mt-2 italic">{char.example}</p>
                    </div>
                  </div>
                  {isSelected && (
                    <div className="w-5 h-5 rounded-full bg-accent flex items-center justify-center flex-shrink-0 mt-1">
                      <Check className="w-3 h-3 text-white" />
                    </div>
                  )}
                </div>
              </button>
            )
          })}
        </div>

        {/* Custom name */}
        <div className="px-4 pt-2 pb-4">
          <div className="bg-bg-elevated border border-border rounded-2xl px-4 py-3">
            <label className="block text-xs text-text-muted mb-1.5">Своє ім'я для персонажа</label>
            <input
              type="text"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder={CHARACTERS.find(c => c.slot === selectedSlot)?.name || 'Ремі'}
              maxLength={20}
              className="w-full bg-transparent text-text-primary placeholder-text-muted/50 text-sm outline-none"
            />
          </div>
        </div>

        {/* Save button */}
        <div className="px-4 pb-6">
          <button
            onClick={handleSave}
            disabled={saving}
            className="w-full py-3.5 rounded-2xl bg-gradient-to-r from-accent to-accent-dim
              text-white font-semibold text-sm transition-all duration-200
              hover:opacity-90 active:scale-[0.98]
              disabled:opacity-50 disabled:cursor-not-allowed
              shadow-sm"
          >
            {saving ? '⏳ Зберігаємо...' : '✓ Зберегти'}
          </button>
        </div>
      </div>
    </div>
  )
}
