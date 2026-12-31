import { useEffect, useLayoutEffect, useRef, type ComponentType } from 'react'
import { Toaster } from 'react-hot-toast'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useUser } from '@/hooks/useUser'
import { openRemyChat, REMY_BOT_URL } from '@/remyBot'
import { BottomNav } from '@/components/layout/BottomNav'
import { IntegrationsTab } from '@/components/tabs/IntegrationsTab'
import { MainTab } from '@/components/tabs/MainTab'
import { NotesTab } from '@/components/tabs/NotesTab'
import { PremiumTab } from '@/components/tabs/PremiumTab'
import { RolesTab } from '@/components/tabs/RolesTab'
import { StatsTab } from '@/components/tabs/StatsTab'
import { ProfileTab } from '@/components/tabs/ProfileTab'
import { ChatScreen } from '@/components/ChatScreen'

const TAB_CONTENT: Record<string, ComponentType> = {
  stats: StatsTab,
  profile: ProfileTab,
  main: MainTab,
  notes: NotesTab,
  integrations: IntegrationsTab,
  premium: PremiumTab,
  roles: RolesTab,
  chat: ChatScreen,
}

export default function App() {
  const { ready } = useTelegram()
  const { activeTab, activeNoteId, theme } = useAppStore()
  const contentRef = useRef<HTMLElement>(null)
  const { isLoading, connectionError, loadUser } = useUser()

  useEffect(() => {
    ready()
  }, [ready])

  useLayoutEffect(() => {
    try {
      localStorage.setItem('remy.firefly.theme', theme)
    } catch {
      // Some Telegram webviews restrict persistent storage.
    }
    document.documentElement.classList.toggle('dark', theme === 'dark')
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#101916' : '#f7f9f5')
  }, [theme])

  useLayoutEffect(() => {
    contentRef.current?.scrollTo(0, 0)
  }, [activeTab, activeNoteId])

  const ActiveTab = TAB_CONTENT[activeTab] ?? MainTab

  return (
    <div className="remy-shell">
      {isLoading ? (
        <main className="remy-app-status" role="status">
          <span className="remy-mark" aria-hidden="true" />
          <p>Завантаження…</p>
        </main>
      ) : connectionError ? (
        <main className="remy-app-status">
          <span className="remy-mark" aria-hidden="true" />
          <h1 className="remy-section-title">Підключення до Remy</h1>
          <p role="alert">{connectionError}</p>
          <button type="button" onClick={() => void loadUser()} className="remy-primary-button">Повторити</button>
          {REMY_BOT_URL && <a href={REMY_BOT_URL} onClick={openRemyChat} target="_blank" rel="noreferrer" className="remy-text-button">
            Відкрити чат Remy
          </a>}
        </main>
      ) : (
        <>
          <main ref={contentRef} key={activeTab} className={`remy-content${activeTab === 'chat' ? ' remy-content-chat' : ''}`}>
            <ActiveTab />
          </main>
          {activeTab !== 'chat' && <BottomNav />}
        </>
      )}

      <Toaster
        position="top-center"
        toastOptions={{
          duration: 3000,
          style: {
            background: 'var(--color-bg-secondary)',
            color: 'var(--color-text-primary)',
            border: '1px solid var(--color-border)',
            borderRadius: '14px',
            fontSize: '14px',
          },
        }}
      />
    </div>
  )
}
