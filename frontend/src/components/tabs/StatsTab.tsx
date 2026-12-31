import { ArrowLeft, ChevronRight } from 'lucide-react'
import { reservePercent } from '@/design'
import { useAppStore } from '@/store/useAppStore'

export function StatsTab() {
  const { user, setActiveTab } = useAppStore()
  if (!user) return null

  const reserve = reservePercent(user.neuron_balance, user.plan)

  return (
    <div className="remy-page">
      <button type="button" className="remy-text-button" onClick={() => setActiveTab('main')}>
        <ArrowLeft size={18} aria-hidden="true" /> Головна
      </button>
      <h1 className="remy-page-title">Запас на сьогодні</h1>
      <section className="remy-card remy-note-body">
        <p className="remy-section-title">{reserve === null ? 'Без ліміту' : `${reserve}% доступно`}</p>
        <p className="text-sm text-text-secondary">
          {reserve === null
            ? 'Remy використовує твій ключ API.'
            : 'Прості прохання витрачають менше запасу, складніші — більше. Розмір щоденного поповнення залежить від тарифу.'}
        </p>
      </section>
      <button className="remy-card remy-note-entry" type="button" onClick={() => setActiveTab('premium')}>
        <span className="remy-mark" aria-hidden="true" /> <strong>Переглянути підписку</strong> <ChevronRight size={17} aria-hidden="true" />
      </button>
    </div>
  )
}
