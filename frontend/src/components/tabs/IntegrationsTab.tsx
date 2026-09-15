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
    setToggling(integration.provider_id)

    try {
      await api.updateIntegration(integration.provider_id, {
        is_enabled: !integration.is_enabled,
        settings: integration.user_settings as Record<string, unknown>,
      })

      const updated = await api.getIntegrations()
      setIntegrations(updated)
      toast.success(integration.is_enabled ? 'Вимкнено' : 'Увімкнено')
    } catch {
      toast.error('Помилка')
    } finally {
      setToggling(null)
    }
  }

  return (
    <div className="px-4 pt-6 pb-2 space-y-4 animate-fade-in">
      <div>
        <h1 className="text-xl font-bold text-text-primary">Зв'язки</h1>
        <p className="text-sm text-text-muted mt-0.5">Інтеграції та провайдери</p>
      </div>

      <div className="space-y-3">
        {integrations.map((integration) => {
          const isSystem = integration.provider_id === 'notes'
          const isLoading = toggling === integration.provider_id
          const statusColor = integration.status?.is_connected
            ? 'bg-success'
            : integration.is_enabled
            ? 'bg-warning'
            : 'bg-text-muted'

          return (
            <div
              key={integration.provider_id}
              className="bg-bg-card rounded-2xl border border-border p-4
                         transition-all duration-200 hover:border-border/80"
            >
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-bg-elevated flex items-center justify-center text-xl flex-shrink-0">
                  {integration.icon}
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold text-text-primary">
                      {integration.display_name}
                    </p>
                    {integration.is_premium_only && (
                      <span className="text-[10px] bg-accent/20 text-accent px-1.5 py-0.5 rounded-full font-medium">
                        Premium
                      </span>
                    )}
                    {/* Status dot */}
                    <span className={`ml-auto w-2 h-2 rounded-full ${statusColor}`} />
                  </div>
                  <p className="text-xs text-text-muted mt-0.5 line-clamp-1">
                    {integration.status?.summary || integration.description}
                  </p>
                </div>

                {/* Toggle */}
                {!isSystem && (
                  <button
                    id={`toggle-${integration.provider_id}`}
                    onClick={() => handleToggle(integration)}
                    disabled={isLoading}
                    className={`relative w-11 h-6 rounded-full transition-all duration-300 flex-shrink-0
                                ${integration.is_enabled ? 'bg-accent' : 'bg-bg-elevated'}
                                ${isLoading ? 'opacity-50' : ''}`}
                    aria-label={`Перемкнути ${integration.display_name}`}
                  >
                    <span
                      className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full
                                  shadow transition-transform duration-300
                                  ${integration.is_enabled ? 'translate-x-5' : 'translate-x-0'}`}
                    />
                  </button>
                )}
              </div>
            </div>
          )
        })}
      </div>

      <p className="text-xs text-text-muted text-center pb-4">
        Більше інтеграцій (Monobank, Нова Пошта) — незабаром ✨
      </p>
    </div>
  )
}
