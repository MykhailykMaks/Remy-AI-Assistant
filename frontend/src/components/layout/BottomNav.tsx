import React from 'react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import {
  Home,
  Link2,
  Crown,
  Settings2,
  BarChart2,
} from 'lucide-react'

const TABS = [
  { id: 'stats',        label: 'Стата',     Icon: BarChart2 },
  { id: 'integrations', label: 'Зв\'язки',  Icon: Link2 },
  { id: 'main',         label: 'Головна',   Icon: Home },
  { id: 'premium',      label: 'Підписка',  Icon: Crown },
  { id: 'roles',        label: 'Налаш.',    Icon: Settings2 },
] as const

export const BottomNav: React.FC = () => {
  const { activeTab, setActiveTab } = useAppStore()
  const { hapticSelection } = useTelegram()

  const handleTabClick = (id: string) => {
    hapticSelection()
    setActiveTab(id)
  }

  return (
    <nav className="fixed bottom-0 left-0 right-0 z-50 pb-safe">
      <div
        className="mx-2 mb-2 flex items-center justify-around
                   bg-bg-secondary/90 backdrop-blur-lg
                   border border-border
                   rounded-2xl h-16 px-1
                   shadow-sm"
      >
        {TABS.map(({ id, label, Icon }) => {
          const isActive = activeTab === id

          return (
            <button
              key={id}
              id={`tab-${id}`}
              onClick={() => handleTabClick(id)}
              className={`flex flex-col items-center justify-center gap-1 px-1 py-2
                          flex-1 rounded-xl transition-all duration-300
                          ${isActive
                            ? 'text-accent'
                            : 'text-text-muted hover:text-text-secondary'
                          }`}
              aria-label={label}
            >
              <div className="relative">
                {isActive && (
                  <span className="absolute inset-0 rounded-lg bg-accent/10 scale-150" />
                )}
                <Icon
                  className={`relative w-5 h-5 transition-all duration-300
                    ${isActive ? 'scale-110 drop-shadow-sm' : ''}`}
                />
              </div>
              <span className={`text-[9px] font-semibold transition-all duration-300 tracking-wide
                ${isActive ? 'opacity-100' : 'opacity-70'}`}>
                {label}
              </span>
            </button>
          )
        })}
      </div>
    </nav>
  )
}
