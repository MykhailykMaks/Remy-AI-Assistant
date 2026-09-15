import React, { useEffect } from 'react'
import { Toaster } from 'react-hot-toast'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useUser } from '@/hooks/useUser'
import { BottomNav } from '@/components/layout/BottomNav'
import { IntegrationsTab } from '@/components/tabs/IntegrationsTab'
import { MainTab } from '@/components/tabs/MainTab'
import { PremiumTab } from '@/components/tabs/PremiumTab'
import { RolesTab } from '@/components/tabs/RolesTab'
import { StatsTab } from '@/components/tabs/StatsTab'
import { ProfileTab } from '@/components/tabs/ProfileTab'
import { ChatScreen } from '@/components/ChatScreen'

const TAB_CONTENT: Record<string, React.FC> = {
  stats:        StatsTab,
  profile:      ProfileTab,
  main:         MainTab,
  integrations: IntegrationsTab,
  premium:      PremiumTab,
  roles:        RolesTab,
  chat:         ChatScreen,
}

const LoadingScreen: React.FC = () => (
  <div className="flex flex-col items-center justify-center h-full gap-4">
    <div className="relative w-16 h-16">
      <div className="absolute inset-0 rounded-full bg-accent/30 animate-ping" />
      <div className="relative w-16 h-16 rounded-full bg-accent/20 flex items-center justify-center">
        <span className="text-3xl">🎙</span>
      </div>
    </div>
    <p className="text-text-muted text-sm">Завантаження...</p>
  </div>
)

const App: React.FC = () => {
  const { ready } = useTelegram()
  const { activeTab, theme } = useAppStore()
  const { isLoading } = useUser()

  useEffect(() => {
    ready()
  }, [ready])

  useEffect(() => {
    if (theme === 'dark') {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [theme])

  if (isLoading) {
    return <LoadingScreen />
  }

  const ActiveTab = TAB_CONTENT[activeTab] ?? MainTab

  return (
    <div className="flex flex-col h-full bg-bg-primary">
      {/* Content area — scrollable, with padding for bottom nav unless in chat */}
      <main className={`flex-1 overflow-y-auto ${activeTab === 'chat' ? '' : 'pb-20'}`}>
        <ActiveTab />
      </main>

      {/* Fixed bottom navigation */}
      {activeTab !== 'chat' && <BottomNav />}

      {/* Toast notifications */}
      <Toaster
        position="top-center"
        toastOptions={{
          duration: 3000,
          style: {
            background: 'hsl(220, 13%, 16%)',
            color: 'hsl(220, 14%, 96%)',
            border: '1px solid hsl(220, 13%, 22%)',
            borderRadius: '12px',
            fontSize: '14px',
          },
        }}
      />
    </div>
  )
}

export default App
