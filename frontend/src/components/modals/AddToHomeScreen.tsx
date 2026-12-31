import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { openRemyChat, REMY_BOT_URL } from '@/remyBot'

interface AddToHomeScreenProps {
  onClose: () => void
}

function shortcutInstructions() {
  const { userAgent, maxTouchPoints } = navigator
  if (/iPad|iPhone|iPod/.test(userAgent) || (/Macintosh/.test(userAgent) && maxTouchPoints > 1)) {
    return 'Додай віджет Telegram із чатом Remy. У Командах також можна створити дію «Відкрити URL» із посиланням нижче й додати її на домашній екран.'
  }
  if (/Android/.test(userAgent)) {
    return 'Затисни домашній екран, додай віджет Telegram і вибери чат Remy. Якщо чат можна винести окремо, Telegram покаже дію додавання ярлика у меню чату.'
  }
  return 'Відкрий Remy у Telegram і закріпи чат для швидкого доступу.'
}

export function AddToHomeScreen({ onClose }: AddToHomeScreenProps) {
  const [copyStatus, setCopyStatus] = useState('')
  const app = window.Telegram?.WebApp
  const supported = app?.initData && app.isVersionAtLeast?.('8.0') && app.addToHomeScreen
  const [status, setStatus] = useState('unknown')

  useEffect(() => {
    if (!supported) return
    const added = () => setStatus('added')
    app.onEvent?.('homeScreenAdded', added)
    app.checkHomeScreenStatus?.(value => setStatus(current => current === 'added' ? current : value))
    return () => app.offEvent?.('homeScreenAdded', added)
  }, [app, supported])

  function install() {
    setStatus('requested')
    try {
      app.addToHomeScreen?.()
    } catch {
      setStatus('unsupported')
    }
  }

  function openLauncher() {
    const url = new URL('/quick.html', window.location.origin).href
    if (app?.initData && app.openLink) app.openLink(url)
    else window.location.assign(url)
  }

  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(REMY_BOT_URL)
      setCopyStatus('Посилання скопійовано')
    } catch {
      setCopyStatus('Виділи посилання й скопіюй його вручну.')
    }
  }

  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center bg-black/60 p-4 backdrop-blur-sm">
      <section
        role="dialog"
        aria-modal="true"
        aria-labelledby="remy-shortcut-title"
        onKeyDown={(event) => { if (event.key === 'Escape') onClose() }}
        className="w-full max-w-md rounded-3xl border border-border bg-bg-secondary p-6 shadow-xl"
      >
        <div className="mb-4 flex items-center justify-between">
          <h2 id="remy-shortcut-title" className="text-lg font-bold text-text-primary">На головний екран</h2>
          <button type="button" onClick={onClose} autoFocus aria-label="Закрити" className="rounded-full p-2 text-text-secondary hover:bg-bg-primary">
            <X className="h-5 w-5" />
          </button>
        </div>
        {supported && status !== 'unsupported' && status !== 'added' && (
          <button type="button" className="remy-primary-button mb-3" onClick={install}>
            Додати ярлик Mini App
          </button>
        )}
        <p role="status" className="mb-3 text-sm">
          {status === 'added' && 'Ярлик Mini App додано.'}
          {status === 'requested' && 'Підтвердь додавання в Telegram і перевір головний екран.'}
          {(!supported || status === 'unsupported') && 'Telegram не підтримує ярлик Mini App на цьому пристрої.'}
        </p>
        {REMY_BOT_URL && <>
          <button type="button" className="remy-primary-button mb-2" onClick={openLauncher}>
            Окремий ярлик чату
          </button>
          <p className="mb-4 text-sm leading-relaxed text-text-secondary">
            Відкрий сторінку в Chrome і вибери «Додати на головний екран». {shortcutInstructions()}
          </p>
          <a
            href={REMY_BOT_URL}
            target="_blank"
            rel="noreferrer"
            onClick={openRemyChat}
            className="block rounded-2xl bg-accent py-3 text-center font-semibold text-[var(--on-accent)]"
          >
            Відкрити чат Remy
          </a>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="select-all text-text-secondary">{REMY_BOT_URL}</span>
            <button type="button" onClick={copyLink} className="rounded-lg px-2 py-1 font-semibold text-accent">
              Копіювати
            </button>
          </div>
          {copyStatus && <p role="status" className="mt-2 text-sm text-text-secondary">{copyStatus}</p>}
        </>}
      </section>
    </div>
  )
}
