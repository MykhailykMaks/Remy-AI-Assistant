import React, { useState } from 'react'
import { X, Share, Plus, Monitor, Smartphone } from 'lucide-react'

interface AddToHomeScreenProps {
  onClose: () => void
}

type Platform = 'ios' | 'android' | 'desktop' | 'unknown'

function detectPlatform(): Platform {
  const ua = navigator.userAgent
  if (/iPad|iPhone|iPod/.test(ua)) return 'ios'
  if (/Android/.test(ua)) return 'android'
  if (/Win|Mac|Linux/.test(navigator.platform)) return 'desktop'
  return 'unknown'
}

const TG_LINK = 'https://t.me/RemyAIBot'

export const AddToHomeScreen: React.FC<AddToHomeScreenProps> = ({ onClose }) => {
  const platform = detectPlatform()
  const [copied, setCopied] = useState(false)

  const copyLink = () => {
    navigator.clipboard?.writeText(TG_LINK).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  const steps: Record<Platform, { title: string; steps: string[]; icon: React.ReactNode }> = {
    ios: {
      title: 'Ярлик на iPhone',
      icon: <Share className="w-5 h-5 text-blue-400" />,
      steps: [
        'Натисни на три крапки (⋯) у правому верхньому куті міні-аппу',
        'Обери "Додати на головний екран" (Add to Home Screen)',
        'Підтвердь додавання. Ярлик з\'явиться на екрані!',
      ],
    },
    android: {
      title: 'Ярлик на Android',
      icon: <Plus className="w-5 h-5 text-green-400" />,
      steps: [
        'Натисни на три крапки (⋮) у правому верхньому куті міні-аппу',
        'Обери "Додати на головний екран" (Add to Home Screen)',
        'Підтвердь додавання. Готово!',
      ],
    },
    desktop: {
      title: 'Ярлик на ПК',
      icon: <Monitor className="w-5 h-5 text-purple-400" />,
      steps: [
        'Функція створення ярликів працює найкраще на мобільних телефонах.',
        'На ПК просто закріпи чат з ботом у Telegram.',
      ],
    },
    unknown: {
      title: 'Швидкий доступ',
      icon: <Smartphone className="w-5 h-5 text-purple-400" />,
      steps: [
        'Натисни меню (⋯ або ⋮) вгорі праворуч',
        'Обери "Додати на головний екран"',
      ],
    },
  }

  const current = steps[platform]

  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-md bg-[#1a1530] border border-white/10 rounded-3xl p-6 shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            {current.icon}
            <h2 className="text-lg font-bold text-white">{current.title}</h2>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center hover:bg-white/20 transition-colors"
          >
            <X className="w-4 h-4 text-white" />
          </button>
        </div>

        {/* Action Button (if supported) */}
        <button
          onClick={() => {
            const tgAny = window.Telegram?.WebApp as any;
            if (tgAny?.addToHomeScreen) {
              tgAny.addToHomeScreen();
              onClose();
            } else {
              if (tgAny?.showAlert) {
                tgAny.showAlert('Автоматичне додавання не підтримується. Використай інструкцію нижче.');
              } else {
                alert('Автоматичне додавання не підтримується. Використай інструкцію нижче.');
              }
            }
          }}
          className="w-full mb-6 py-3 rounded-2xl bg-accent text-white font-semibold hover:bg-accent-glow transition-colors"
        >
          Додати автоматично 🚀
        </button>

        {/* Steps */}
        <div className="space-y-3 mb-6">
          {current.steps.map((step, i) => (
            <div key={i} className="flex gap-3 items-start">
              <div className="w-6 h-6 rounded-full bg-purple-500/20 border border-purple-400/30 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-[11px] font-bold text-purple-300">{i + 1}</span>
              </div>
              <p className="text-sm text-white/70 leading-relaxed">{step}</p>
            </div>
          ))}
        </div>

        {/* Divider */}
        <div className="border-t border-white/10 my-4" />

        {/* Alternative — Telegram deeplink */}
        <div className="space-y-2">
          <p className="text-xs text-white/40 text-center">Або збережи пряме посилання на бота:</p>
          <div className="flex gap-2">
            <div className="flex-1 bg-white/5 border border-white/10 rounded-2xl px-4 py-3">
              <p className="text-sm text-purple-300 font-mono truncate">{TG_LINK}</p>
            </div>
            <button
              onClick={copyLink}
              className={`px-4 py-3 rounded-2xl font-semibold text-sm transition-all duration-200 
                ${copied
                  ? 'bg-green-500/20 text-green-400 border border-green-400/30'
                  : 'bg-purple-500/20 text-purple-300 border border-purple-400/30 hover:bg-purple-500/30'
                }`}
            >
              {copied ? '✓' : 'Копіювати'}
            </button>
          </div>
        </div>

        {/* Close button */}
        <button
          onClick={onClose}
          className="w-full mt-4 py-3 rounded-2xl bg-white/5 text-white/50 text-sm hover:bg-white/10 transition-colors"
        >
          Зрозуміло
        </button>
      </div>
    </div>
  )
}
