import { useState } from 'react'
import { Check, Zap, Crown, Key, Leaf, ChevronDown } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { api } from '@/api/client'
import toast from 'react-hot-toast'

const PLANS = [
  {
    id: 'free',
    name: 'Free',
    price: '0₴',
    period: 'завжди',
    features: [
      '20 запитів на день',
      'GPT-5.4 mini',
      'Голосові запити (Whisper)',
      'Нотатки та нагадування',
      'Погода та календар',
      '10 повідомлень контексту',
    ],
    missing: ['Голосові відповіді (TTS)', 'GPT-5.4', 'Розширений контекст'],
  },
  {
    id: 'plus',
    name: 'Plus',
    price: '99₴',
    period: '/міс',
    features: [
      '100 запитів на день',
      'GPT-5.4 mini',
      'Голосові запити (Whisper)',
      'Всі інструменти',
      'Пам\'ять (до 30 повідомлень)',
    ],
    missing: ['Голосові відповіді (TTS)', 'GPT-5.4'],
  },
  {
    id: 'premium',
    name: 'Premium',
    price: '199₴',
    period: '/міс',
    features: [
      '200 запитів на день',
      'GPT-5.4 (розумніший)',
      'Голосові запити (Whisper)',
      'Голосові відповіді (TTS)',
      'Всі інструменти',
      '50 повідомлень контексту',
    ],
    missing: [],
  },
  {
    id: 'byok',
    name: 'BYOK',
    price: 'Свій ключ',
    period: '',
    features: [
      'Необмежено запитів',
      'GPT-5.4 (свій ключ)',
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

  const [expanded, setExpanded] = useState('')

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
    <div className="remy-page">
      <h1 className="remy-page-title">Підписка</h1>


      <div className="tier-list">
        {PLANS.map((plan, index) => {
          const isCurrent = currentPlan === plan.id
          const open = expanded === plan.id
          const Icon = [Leaf, Zap, Crown, Key][index]
          return (
            <section className="remy-card tier" key={plan.id} data-plan={plan.id}>
              <button className="tier-head" aria-expanded={open}
                onClick={() => setExpanded(open ? '' : plan.id)}>
                <span className="tile"><Icon size={21}/></span>
                <span><b>{plan.name}</b>{isCurrent && <small>Активний</small>}</span>
                <span className="tier-price">{plan.price}<small>{plan.period}</small></span>
                <ChevronDown size={16}/>
              </button>
              <p className="tier-limit">{plan.features[0]}</p>
              {open && <div className="tier-info">
                {plan.features.slice(1).map(feature => <p key={feature}><Check size={15}/>{feature}</p>)}
                {plan.missing.length > 0 && <small>Не входить у план — {plan.missing.join(', ')}</small>}
                {!isCurrent && <button className="tier-action" onClick={() => handleUpgrade(plan.id)}>
                  {plan.id === 'byok' ? (showByokInput ? 'Закрити' : 'Підключити свій ключ') : 'Перейти на ' + plan.name}
                </button>}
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
                        className="w-full mt-2 py-2 bg-warning text-[var(--on-accent)] font-semibold text-sm rounded-lg hover:brightness-110 disabled:opacity-50"
                      >
                        {isSavingKey ? 'Збереження...' : 'Зберегти ключ'}
                      </button>
                    </div>
                  )}
              </div>}
            </section>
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
