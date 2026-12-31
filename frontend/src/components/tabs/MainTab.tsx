import { useEffect, useRef, useState, type CSSProperties } from 'react'
import { ArrowRight, ChevronRight, FileText, Keyboard, X, Mic, Moon, Settings, Square, Sun } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useAudioRecorder } from '@/hooks/useAudioRecorder'
import { Firefly } from '@/components/ui/Firefly'
import { noteTitle, reservePercent } from '@/design'

let lastShownReserve: { userId: string; percent: number } | null = null

export function MainTab() {
  const { user, notes, openNote, setActiveTab, theme, setTheme, setVoiceBlobToProcess } = useAppStore()
  const { hapticImpact } = useTelegram()
  const meter = useRef<HTMLDivElement>(null)
  const { isRecording, isRequesting, startRecording, stopRecording } = useAudioRecorder(meter)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    if (!isRecording) return
    const startedAt = Date.now()
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - startedAt) / 1000)), 250)
    return () => window.clearInterval(timer)
  }, [isRecording])

  const userId = user?.id
  const reserve = user ? reservePercent(user.neuron_balance, user.plan) : null
  const lastReserve = useRef(lastShownReserve).current
  const previousPercent = lastReserve?.userId === userId ? lastReserve?.percent : undefined

  useEffect(() => {
    if (userId && reserve !== null) lastShownReserve = { userId, percent: reserve }
  }, [reserve, userId])

  if (!user) return null

  const latest = notes[0]
  const reserveLabel = reserve === null ? 'Без ліміту' : `${reserve}%`
  const time = `${Math.floor(elapsed / 60)}:${String(elapsed % 60).padStart(2, '0')}`
  const micLabel = isRequesting ? 'Доступ до мікрофона…' : isRecording ? 'Завершити запис' : 'Записати голос'

  function navigate(tab: string) {
    hapticImpact('light')
    setActiveTab(tab)
  }

  async function handleMicrophone() {
    hapticImpact('heavy')
    if (isRecording) {
      const blob = await stopRecording()
      if (blob) {
        setVoiceBlobToProcess(blob)
        setActiveTab('chat')
      }
    } else {
      setElapsed(0)
      void startRecording()
    }
  }

  return (
    <div ref={meter} className={isRecording ? 'remy-home is-listening' : 'remy-home'}>
      <header className="remy-home-header">
        <h1 className="remy-wordmark" aria-label="Remy AI Assistant">
          <span className="remy-mark" aria-hidden="true" />
          <span><span className="remy-lettering" aria-hidden="true" /><small>AI ASSISTANT</small></span>
        </h1>
        <button
          type="button"
          className="remy-icon-button"
          aria-label={theme === 'dark' ? 'Світла тема' : 'Темна тема'}
          onClick={() => { hapticImpact('light'); setTheme(theme === 'dark' ? 'light' : 'dark') }}
        >
          {theme === 'dark' ? <Sun /> : <Moon />}
        </button>
        <button type="button" className="remy-icon-button" aria-label="Мій Remy" onClick={() => navigate('roles')}>
          <Settings />
        </button>
      </header>

      <button type="button" className="remy-spirit" aria-label="Голос і характер" onClick={() => navigate('roles')}>
        <Firefly />
      </button>
      <p className="remy-voice-status" aria-live="polite">
        {isRecording ? 'Слухаю' : isRequesting ? 'Доступ до мікрофона…' : 'Я на зв’язку'}
      </p>

      <button type="button" className="remy-reserve" aria-label={`Запас на сьогодні ${reserveLabel}`} onClick={() => navigate('stats')}>
        <span className="remy-reserve-track" aria-hidden="true">
          <span
            className={`remy-reserve-remaining${previousPercent !== undefined && previousPercent !== reserve ? ' has-changed' : ''}`}
            style={{ width: `${reserve ?? 100}%`, '--remy-reserve-from': `${previousPercent ?? reserve ?? 100}%` } as CSSProperties}
          />
        </span>
        <strong>{reserveLabel}</strong>
        <ArrowRight size={19} aria-hidden="true" />
      </button>

      <section className="remy-voice-stage" aria-label="Голосовий запит">
        <button type="button" className="remy-mic" disabled={isRequesting}
          onClick={() => void handleMicrophone()} aria-label={micLabel}>
          {isRecording ? <Square fill="currentColor" /> : <Mic />}
        </button>
        <button type="button" className="remy-icon-button absolute right-[10%] bg-bg-secondary"
          aria-label={isRecording ? 'Скасувати запис' : 'Написати Remy'} disabled={isRequesting}
          onClick={() => isRecording ? void stopRecording() : navigate('chat')}>
          {isRecording ? <X /> : <Keyboard />}
        </button>
        {isRecording && <time className="remy-mic-time">{time}</time>}
      </section>

      <button
        type="button"
        className="remy-card remy-note-entry"
        onClick={() => {
          hapticImpact('light')
          if (latest) openNote(latest.id)
          else setActiveTab('notes')
        }}
      >
        <FileText size={23} aria-hidden="true" />
        <span className="remy-note-entry-text">
          <strong>{latest ? 'Остання нотатка' : 'Нотатки'}</strong>
          <span>{latest ? noteTitle(latest) : 'Тут з’явиться те, що ти попросиш записати'}</span>
        </span>
        <ChevronRight size={18} aria-hidden="true" />
      </button>
    </div>
  )
}
