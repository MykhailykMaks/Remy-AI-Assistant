import { useDeferredValue, useState } from 'react'
import { ArrowLeft, ChevronRight, Search } from 'lucide-react'
import { api } from '@/api/client'
import { noteTitle } from '@/design'
import { useAppStore } from '@/store/useAppStore'

const dateLabel = (value: string) => new Date(value).toLocaleDateString('uk-UA', { day: 'numeric', month: 'short', year: 'numeric' })

const PAGE_SIZE = 50

export function NotesTab() {
  const { notes, setNotes, activeNoteId, openNote, setActiveTab } = useAppStore()
  const [query, setQuery] = useState('')
  const [pageSize, setPageSize] = useState(() => Math.max(PAGE_SIZE, notes.length))
  const [hasMore, setHasMore] = useState(true)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(false)
  const search = useDeferredValue(query.trim().toLocaleLowerCase('uk'))
  const selected = notes.find((note) => note.id === activeNoteId)
  const visible = notes.filter((note) =>
    !search || [note.title ?? '', note.content, ...note.tags].some((value) => value.toLocaleLowerCase('uk').includes(search)),
  )

  async function loadMore() {
    setLoading(true)
    setError(false)
    try {
      // Read the expanded result as one page, so newer notes can't shift the offset.
      const nextPage = await api.getNotes(pageSize + PAGE_SIZE)
      setNotes(nextPage)
      setPageSize(pageSize + PAGE_SIZE)
      setHasMore(nextPage.length === pageSize + PAGE_SIZE)
    } catch {
      setError(true)
    } finally {
      setLoading(false)
    }
  }

  if (selected) {
    return (
      <div className="remy-page">
        <button type="button" className="remy-text-button" onClick={() => setActiveTab('notes')}>
          <ArrowLeft size={18} aria-hidden="true" /> Усі нотатки
        </button>
        <h1 className="remy-page-title remy-note-title">{noteTitle(selected)}</h1>
        <time className="copper text-sm">{dateLabel(selected.created_at)}</time>
        <article className="remy-card remy-note-body">
          <p>{selected.content}</p>
          {selected.tags.length > 0 && (
            <ul className="remy-note-tags" aria-label="Теги">
              {selected.tags.map((tag, index) => <li key={`${tag}-${index}`}>{tag}</li>)}
            </ul>
          )}
        </article>
      </div>
    )
  }

  return (
    <div className="remy-page">
      <header className="remy-page-header">
        <h1 className="remy-page-title">Нотатки</h1>
        <span className="copper text-sm">{visible.length}</span>
      </header>

      <label className="remy-card remy-search">
        <Search size={20} aria-hidden="true" />
        <input type="search" placeholder="Пошук нотаток" aria-label="Пошук нотаток" value={query} onChange={(event) => setQuery(event.target.value)} />
      </label>

      {visible.length > 0 ? (
        <ul className="remy-notes-list">
          {visible.map((note) => (
            <li key={note.id}>
              <button type="button" className="remy-card journal-entry" onClick={() => openNote(note.id)}>
                  <time>{dateLabel(note.created_at)}</time>
                  <ChevronRight size={17} aria-hidden="true" />
                  <strong>{noteTitle(note)}</strong>
                  {note.title && <span className="line-clamp-2">{note.content}</span>}
                  {note.tags.length > 0 && <small>{note.tags.map(tag => '#' + tag).join('  ')}</small>}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="remy-card remy-empty">
          {search ? 'Немає збігів у завантажених нотатках.' : 'Тут з’явиться те, що ти попросиш Remy записати.'}
        </p>
      )}
      {hasMore && notes.length === pageSize && (
        <button type="button" className="remy-card remy-more" disabled={loading} onClick={() => void loadMore()}>
          {loading ? 'Завантаження…' : 'Завантажити ще'}
        </button>
      )}
      {error && <p role="alert" className="text-sm text-danger">Не вдалося завантажити нотатки. Спробуй ще раз.</p>}
    </div>
  )
}
