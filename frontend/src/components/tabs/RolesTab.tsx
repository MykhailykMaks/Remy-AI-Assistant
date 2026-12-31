import { useEffect, useState } from 'react'
import { Firefly } from '../ui/Firefly'
import { Check } from 'lucide-react'
import toast from 'react-hot-toast'
import { api } from '@/api/client'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import type { Character } from '@/types'

const examples: Record<string, string> = {
  itasist: 'Я тут. Що розрулюємо?',
  official: 'Вітаю! Чим можу допомогти?',
  surzhyk: 'Здоров, шо там у тебе?',
}

export function RolesTab() {
  const { user, setUser } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()
  const [characters, setCharacters] = useState<Character[]>([])
  const [saving, setSaving] = useState<string | null>(null)
  const [loadError, setLoadError] = useState(false)

  useEffect(() => {
    let ignore = false
    api.getCharacters().then(
      (data) => { if (!ignore) setCharacters(data) },
      () => { if (!ignore) setLoadError(true) },
    )
    return () => { ignore = true }
  }, [])

  async function selectCharacter(slot: string) {
    if (saving || user?.character_slot === slot) return
    hapticImpact('light')
    setSaving(slot)
    try {
      setUser(await api.updateCharacter(slot))
      hapticNotification('success')
      toast.success('Характер збережено')
    } catch {
      toast.error('Не вдалося змінити характер')
    } finally {
      setSaving(null)
    }
  }

  return (
    <div className="remy-page">
      <h1 className="remy-page-title">Мій Remy</h1>

      <section className="remy-character-preview copper-panel" aria-label="Приклад відповіді">
        <Firefly className="remy-character-art" />
        <p>{examples[user?.character_slot ?? 'itasist'] ?? examples.itasist}</p>
      </section>

      <section aria-labelledby="remy-character-heading">
        <h2 id="remy-character-heading" className="remy-section-title">Характер</h2>
        {loadError ? (
          <p role="alert" className="remy-card remy-empty">Не вдалося завантажити характери.</p>
        ) : (
          <div className="remy-character-list">
            {characters.map((character) => {
              const active = user?.character_slot === character.slot
              return (
                <button
                  key={character.slot}
                  type="button"
                  className="remy-card remy-character-option"
                  aria-pressed={active}
                  disabled={saving !== null}
                  onClick={() => void selectCharacter(character.slot)}
                >
                  <span className="remy-character-radio" aria-hidden="true">{active && <Check size={15} />}</span>
                  <span>{character.default_name}<small>{character.description}</small></span>
                  {saving === character.slot && <span className="remy-character-saving">Збереження…</span>}
                </button>
              )
            })}
          </div>
        )}
      </section>
    </div>
  )
}
