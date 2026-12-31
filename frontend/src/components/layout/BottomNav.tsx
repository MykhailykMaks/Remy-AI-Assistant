import { Star, FileText, Home, Link2, UserRound } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'

const TABS = [
  { id: 'notes', label: 'Нотатки', Icon: FileText },
  { id: 'integrations', label: 'Зв’язки', Icon: Link2 },
  { id: 'main', label: 'Головна', Icon: Home },
  { id: 'premium', label: 'Підписка', Icon: Star },
  { id: 'profile', label: 'Профіль', Icon: UserRound },
] as const

export function BottomNav() {
  const { activeTab, setActiveTab } = useAppStore()
  const { hapticSelection } = useTelegram()

  return (
    <nav className="remy-nav" aria-label="Навігація Remy">
      {TABS.map(({ id, label, Icon }) => (
        <button
          key={id}
          id={`tab-${id}`}
          type="button"
          aria-current={activeTab === id ? 'page' : undefined}
          onClick={() => { hapticSelection(); setActiveTab(id) }}
        >
          <Icon size={25} strokeWidth={1.7} aria-hidden="true" />
          <span className="sr-only">{label}</span>
        </button>
      ))}
    </nav>
  )
}
