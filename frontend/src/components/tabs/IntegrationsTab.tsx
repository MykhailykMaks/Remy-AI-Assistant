import { NotebookPen, CloudSun, CalendarDays, Link2, LockKeyhole, Orbit } from 'lucide-react'
import React, { useState } from 'react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { api } from '@/api/client'
import toast from 'react-hot-toast'
import type { Integration } from '@/types'

export const IntegrationsTab: React.FC = () => {
  const { integrations, setIntegrations } = useAppStore()
  const { hapticImpact } = useTelegram()
  const [toggling, setToggling] = useState<string | null>(null)

  const handleToggle = async (integration: Integration) => {
    if (integration.provider_id === 'notes') return // системный, нельзя отключить

    hapticImpact('light')
    const enabled = !integration.is_enabled
    setToggling(integration.provider_id)

    try {
      await api.updateIntegration(integration.provider_id, {
        is_enabled: enabled,
        settings: integration.user_settings as Record<string, unknown>,
      })

      const updated = await api.getIntegrations()
      setIntegrations(updated)
      toast.success(enabled ? 'Увімкнено' : 'Вимкнено')
    } catch {
      toast.error('Помилка')
    } finally {
      setToggling(null)
    }
  }

  return (
    <div className="remy-page">
      <h1 className="remy-page-title">Зв’язки</h1>
      <section className="copper-panel service-summary">
        <Orbit size={58} strokeWidth={1.25}/>
        <div><strong>Увімкнено {integrations.filter(i => i.is_enabled).length} з {integrations.length}</strong>
          <p>Обери, з якими сервісами працюватиме Remy.</p></div>
      </section>
      <h2 className="group-title">Сервіси</h2>
      <div className="remy-card rows">
        {integrations.map((item) => {
          const id = item.provider_id
          const Icon = ({notes: NotebookPen, weather: CloudSun, calendar: CalendarDays} as Record<string, typeof Link2>)[id] ?? Link2
          return (
            <div key={id} className="setting-row">
              <span className="tile"><Icon size={21}/></span>
              <div><b>{item.display_name}</b>
                {item.is_premium_only && <small className="copper">Premium</small>}
                <small>{item.status?.summary || item.description}</small>
                {item.is_enabled && item.status?.is_connected === false && <small className="copper">Немає з’єднання</small>}
              </div>
              {id === 'notes' ? <LockKeyhole size={17} aria-label="Завжди ввімкнено"/> :
                <button id={'toggle-' + id} className="service-switch" role="switch"
                  aria-checked={item.is_enabled} aria-label={item.display_name}
                  disabled={toggling !== null} onClick={() => handleToggle(item)} />}
            </div>
          )
        })}
      </div>
      <p className="text-sm text-text-muted">Незабаром — Monobank та Нова пошта</p>
    </div>
  )
}
