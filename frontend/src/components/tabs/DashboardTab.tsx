import React from 'react'
import { useAppStore } from '@/store/useAppStore'
import { Bell, StickyNote, CloudSun } from 'lucide-react'
import { format } from 'date-fns'
import { uk } from 'date-fns/locale'

export const DashboardTab: React.FC = () => {
  const { reminders, notes, integrations } = useAppStore()

  const pendingReminders = reminders.filter((r) => !r.is_sent)
  const weatherIntegration = integrations.find((i) => i.provider_id === 'weather')
  const recentNotes = notes.slice(0, 3)

  return (
    <div className="px-4 pt-6 pb-2 space-y-4 animate-fade-in overflow-y-auto">
      <h1 className="text-xl font-bold text-text-primary">Дашборд</h1>

      {/* Weather widget */}
      {weatherIntegration?.is_enabled && weatherIntegration.status?.is_connected && (
        <div className="bg-gradient-to-br from-bg-card to-bg-elevated rounded-2xl p-4 border border-border">
          <div className="flex items-center gap-2 mb-2">
            <CloudSun className="w-5 h-5 text-warning" />
            <span className="text-sm font-semibold text-text-secondary">Погода</span>
          </div>
          <p className="text-text-primary font-medium">
            {weatherIntegration.status.summary}
          </p>
          {weatherIntegration.status.data && (
            <p className="text-xs text-text-muted mt-1">
              {String((weatherIntegration.status.data as Record<string, unknown>).city || '')}
            </p>
          )}
        </div>
      )}

      {/* Upcoming Reminders */}
      <div className="bg-bg-card rounded-2xl border border-border overflow-hidden">
        <div className="flex items-center gap-2 px-4 pt-4 pb-2">
          <Bell className="w-4 h-4 text-accent" />
          <span className="text-sm font-semibold text-text-secondary">
            Нагадування
          </span>
          {pendingReminders.length > 0 && (
            <span className="ml-auto text-xs bg-accent/20 text-accent px-2 py-0.5 rounded-full">
              {pendingReminders.length}
            </span>
          )}
        </div>

        {pendingReminders.length === 0 ? (
          <p className="px-4 pb-4 text-sm text-text-muted">Немає активних нагадувань</p>
        ) : (
          <ul className="divide-y divide-border">
            {pendingReminders.slice(0, 5).map((r) => (
              <li key={r.id} className="px-4 py-3 flex justify-between items-start gap-3">
                <p className="text-sm text-text-primary line-clamp-2 flex-1">{r.text}</p>
                <p className="text-xs text-text-muted whitespace-nowrap">
                  {format(new Date(r.remind_at), 'd MMM HH:mm', { locale: uk })}
                </p>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Recent Notes */}
      <div className="bg-bg-card rounded-2xl border border-border overflow-hidden">
        <div className="flex items-center gap-2 px-4 pt-4 pb-2">
          <StickyNote className="w-4 h-4 text-success" />
          <span className="text-sm font-semibold text-text-secondary">
            Останні нотатки
          </span>
          <span className="ml-auto text-xs text-text-muted">
            {notes.length} всього
          </span>
        </div>

        {recentNotes.length === 0 ? (
          <p className="px-4 pb-4 text-sm text-text-muted">Нотаток ще немає</p>
        ) : (
          <ul className="divide-y divide-border">
            {recentNotes.map((note) => (
              <li key={note.id} className="px-4 py-3">
                {note.title && (
                  <p className="text-xs text-text-muted font-medium mb-0.5">{note.title}</p>
                )}
                <p className="text-sm text-text-primary line-clamp-2">{note.content}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
