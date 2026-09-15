import { useState } from 'react'
import { Check, Zap, Crown, Key } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { api } from '@/api/client'
import toast from 'react-hot-toast'

const PLANS = [
  {
    id: 'free',
    name: 'Free',
    emoji: '🌱',
    price: '0₴',
    period: 'завжди',
    color: 'from-border to-bg-card',
    border: 'border-border',
    tag: null,
    features: [
      '20 запитів на день',
      'GPT-4o mini',
      'Голосові запити (Whisper)',
      'Нотатки та нагадування',
      'Погода та календар',
      '10 повідомлень контексту',
    ],
    missing: ['Голосові відповіді (TTS)', 'GPT-4o', 'Розширений контекст'],
  },
  {
    id: 'plus',
    name: 'Plus',
    emoji: '⚡',
    price: '99₴',
    period: '/міс',
    color: 'from-accent/10 to-accent-dim/10',
    border: 'border-accent/30',
    tag: 'Хіт',
    features: [
      '100 запитів на день',
      'GPT-4o mini',
      'Голосові запити (Whisper)',
      'Всі інструменти',
      'Пам\'ять (до 30 повідомлень)',
    ],
    missing: ['Голосові відповіді (TTS)', 'GPT-4o'],
  },
  {
    id: 'premium',
    name: 'Premium',
    emoji: '👑',
    price: '199₴',
    period: '/міс',
    color: 'from-accent/30 to-accent-dim/30',
    border: 'border-accent-glow/50',
    tag: 'Популярний',
    features: [
      '200 запитів на день',
      'GPT-4o (розумніший)',
      'Голосові запити (Whisper)',
      '🔊 Голосові відповіді (TTS)',
      'Всі інструменти',
      '50 повідомлень контексту',
    ],
    missing: [],
  },
  {
    id: 'byok',
    name: 'BYOK',
    emoji: '🔑',
    price: 'Свій ключ',
    period: '',
    color: 'from-warning/20 to-orange-500/20',
    border: 'border-warning/30',
    tag: 'Pro',
    features: [
      'Необмежено запитів',
      'GPT-4o (свій ключ)',
      'Голосові запити та відповіді',
      'Всі інструменти',
      '100 повідомлень контексту',
      'Жодної підписки — платиш OpenAI напряму',
    ],
    missing: [],
  },
]

export const PremiumTab: React.FC = () => {
  const { user, setUser } = useAppStore()
  const { hapticImpact } = useTelegram()

  const [byokKey, setByokKey] = useState('')
  const [isSavingKey, setIsSavingKey] = useState(false)
  const [showByokInput, setShowByokInput] = useState(false)

  const currentPlan = user?.plan || 'free'

  const handleUpgrade = (planId: string) => {
    hapticImpact('medium')
    if (planId === 'byok') {
      setShowByokInput(!showByokInput)
    } else {
      toast('Оплата у розробці. Скоро! 🚀', {
        duration: 3000,
        icon: '👑',
        style: {
          background: 'var(--color-bg-secondary)',
          color: 'var(--color-text-primary)',
          border: '1px solid var(--color-accent)',
          borderRadius: '16px',
        },
      })
    }
  }

  const handleSaveByok = async () => {
    if (!byokKey.trim()) {
      toast.error('Введи ключ!')
      return
    }
    
    hapticImpact('light')
    setIsSavingKey(true)
    try {
      const updatedUser = await api.updateMe({ byok_key: byokKey.trim() })
      setUser(updatedUser)
      toast.success('BYOK ключ збережено!')
      setByokKey('')
      setShowByokInput(false)
    } catch (e) {
      toast.error('Помилка при збереженні')
    } finally {
      setIsSavingKey(false)
    }
  }

  return (
    <div className="flex flex-col h-full px-4 pt-5 pb-4 gap-4 overflow-y-auto animate-fade-in">
      {/* Header */}
      <div className="text-center px-2">
        <div className="text-3xl mb-2">👑</div>
        <h1 className="text-xl font-bold text-text-primary">Тарифи Remy</h1>
        <p className="text-sm text-text-muted mt-1">Обери план під свої потреби</p>
      </div>

      {/* Plan cards */}
      <div className="space-y-3">
        {PLANS.map((plan) => {
          const isCurrent = currentPlan === plan.id

          return (
            <div
              key={plan.id}
              className={`rounded-3xl border bg-gradient-to-br ${plan.color} ${plan.border}
                ${isCurrent ? 'ring-2 ring-accent' : ''}
                overflow-hidden transition-all duration-200`}
            >
              {/* Card header */}
              <div className="px-5 pt-5 pb-3">
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xl">{plan.emoji}</span>
                      <span className="font-bold text-text-primary text-base">{plan.name}</span>
                      {plan.tag && (
                        <span className="text-[10px] bg-accent/20 text-accent font-semibold border border-accent/30 rounded-full px-2 py-0.5">
                          {plan.tag}
                        </span>
                      )}
                      {isCurrent && (
                        <span className="text-[10px] bg-success/20 text-success font-semibold border border-success/30 rounded-full px-2 py-0.5">
                          Активний
                        </span>
                      )}
                    </div>
                    <div className="flex items-baseline gap-1">
                      <span className="text-2xl font-black text-text-primary">{plan.price}</span>
                      {plan.period && <span className="text-xs text-text-muted">{plan.period}</span>}
                    </div>
                  </div>
                  {plan.id === 'premium' && <Crown className="w-8 h-8 text-accent opacity-50" />}
                  {plan.id === 'plus' && <Zap className="w-8 h-8 text-accent-glow opacity-50" />}
                  {plan.id === 'byok' && <Key className="w-8 h-8 text-warning opacity-50" />}
                  {plan.id === 'free' && <Zap className="w-8 h-8 text-text-muted opacity-30" />}
                </div>
              </div>

              {/* Features */}
              <div className="px-5 pb-4 space-y-1.5">
                {plan.features.map((f) => (
                  <div key={f} className="flex items-center gap-2">
                    <Check className="w-3.5 h-3.5 text-success flex-shrink-0" />
                    <span className="text-xs text-text-secondary">{f}</span>
                  </div>
                ))}
                {plan.missing.map((f) => (
                  <div key={f} className="flex items-center gap-2 opacity-40">
                    <span className="w-3.5 h-3.5 flex items-center justify-center text-text-muted flex-shrink-0 text-[10px]">✕</span>
                    <span className="text-xs text-text-muted line-through">{f}</span>
                  </div>
                ))}
              </div>

              {/* CTA & BYOK logic */}
              {!isCurrent && (
                <div className="px-4 pb-4">
                  <button
                    onClick={() => handleUpgrade(plan.id)}
                    className={`w-full py-3 rounded-2xl font-semibold text-sm transition-all duration-200 active:scale-[0.98]
                      ${plan.id === 'premium' || plan.id === 'plus'
                        ? 'bg-gradient-to-r from-accent to-accent-dim text-white shadow-md hover:opacity-90'
                        : plan.id === 'byok'
                          ? 'bg-warning/10 text-warning border border-warning/30 hover:bg-warning/20'
                          : 'bg-bg-elevated text-text-secondary hover:bg-bg-card'
                      }`}
                  >
                    {plan.id === 'byok' ? (showByokInput ? 'Закрити' : '🔑 Підключити свій ключ') : `Перейти на ${plan.name}`}
                  </button>

                  {/* BYOK Input Field */}
                  {plan.id === 'byok' && showByokInput && (
                    <div className="mt-3 bg-bg-primary border border-border rounded-xl p-3 animate-fade-in">
                      <p className="text-xs text-text-muted mb-2">
                        Ключ OpenAI (починається з sk-...)
                      </p>
                      <input
                        type="password"
                        value={byokKey}
                        onChange={e => setByokKey(e.target.value)}
                        placeholder="sk-..."
                        className="w-full bg-bg-secondary text-text-primary text-sm px-3 py-2 rounded-lg border border-border outline-none focus:border-accent"
                      />
                      <button
                        onClick={handleSaveByok}
                        disabled={isSavingKey || !byokKey.trim()}
                        className="w-full mt-2 py-2 bg-warning text-white font-semibold text-sm rounded-lg hover:brightness-110 disabled:opacity-50"
                      >
                        {isSavingKey ? 'Збереження...' : 'Зберегти ключ'}
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Note */}
      <p className="text-center text-xs text-text-muted pb-2 mt-4">
        Платіжна система у розробці. Підписки будуть доступні незабаром.
      </p>
    </div>
  )
}
