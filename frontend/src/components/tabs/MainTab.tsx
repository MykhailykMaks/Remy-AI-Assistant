import React, { useState } from 'react'
import { Mic, Home, User, Newspaper, Gift, ChevronRight } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useAudioRecorder } from '@/hooks/useAudioRecorder'
import { AddToHomeScreen } from '@/components/modals/AddToHomeScreen'
import toast from 'react-hot-toast'

const CHARACTER_EMOJIS: Record<string, string> = {
  itasist: '🤖',
  official: '🎩',
  surzhyk: '😎',
}

export const MainTab: React.FC = () => {
  const { user, setActiveTab, theme, setTheme, setVoiceBlobToProcess } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()
  const { isRecording, startRecording, stopRecording } = useAudioRecorder()

  const [showAddToHome, setShowAddToHome] = useState(false)

  if (!user) return null

  const charSlot = user.character_slot || 'itasist'
  const charName = user.character_custom_name || (charSlot === 'itasist' ? 'Техно' : charSlot === 'official' ? 'Асистент' : 'Бро')
  const charEmoji = CHARACTER_EMOJIS[charSlot] || '🤖'

  const balance = user.neuron_balance ?? 0
  const maxBalance = user.plan === 'free' ? 100 : user.plan === 'plus' ? 500 : 2000
  const limitPercent = Math.min(Math.round((balance / maxBalance) * 100), 100)

  const handleReferral = () => {
    if (!user.referral_code) return
    hapticImpact('light')
    const link = `https://t.me/RemyAIBot?start=${user.referral_code}`
    navigator.clipboard?.writeText(link).then(() => {
      hapticNotification('success')
      toast.success('Посилання скопійовано!', { id: 'referral' })
    })
  }

  const toggleTheme = () => {
    hapticImpact('light')
    setTheme(theme === 'dark' ? 'light' : 'dark')
  }

  return (
    <>
      <div className="flex flex-col h-full px-5 pt-8 pb-4 gap-8 animate-fade-in">
        
        {/* Top Controls Row */}
        <div className="flex justify-between items-stretch gap-4">
          {/* Character Box */}
          <button
            onClick={() => { hapticImpact('light'); setActiveTab('roles') }}
            className="flex flex-col justify-center items-start bg-bg-secondary border border-border p-5 rounded-3xl shadow-sm active:scale-95 transition-all flex-1 relative overflow-hidden"
          >
            {/* Subtle background glow */}
            <div className="absolute -top-4 -right-4 w-20 h-20 bg-accent/5 rounded-full blur-xl" />
            <span className="text-3xl mb-1 relative z-10">{charEmoji}</span>
            <div className="flex items-center justify-between w-full mt-2 relative z-10">
              <span className="text-[15px] font-bold text-text-primary truncate">{charName}</span>
              <ChevronRight className="w-4 h-4 text-text-muted" />
            </div>
            <span className="text-[10px] text-text-muted mt-0.5 uppercase tracking-widest font-medium relative z-10">Змінити</span>
          </button>

          <div className="flex flex-col items-end justify-between gap-3">
             <div className="flex items-center gap-2">
                {/* Theme toggler */}
                <button
                  onClick={toggleTheme}
                  className="w-11 h-11 flex items-center justify-center bg-bg-secondary border border-border rounded-full shadow-sm active:scale-95 transition-all"
                >
                  <span className="text-lg">{theme === 'dark' ? '🌙' : '☀️'}</span>
                </button>
                {/* Home screen shortcut */}
                <button
                  onClick={() => { hapticImpact('light'); setShowAddToHome(true) }}
                  className="w-11 h-11 flex items-center justify-center bg-bg-secondary border border-border rounded-full shadow-sm active:scale-95 transition-all"
                >
                  <Home className="w-5 h-5 text-text-secondary" />
                </button>
             </div>
             
            {/* Profile Circle */}
            <button
              onClick={() => { hapticImpact('light'); setActiveTab('profile') }}
              className="px-4 py-3 bg-bg-secondary border border-border rounded-full shadow-sm active:scale-95 transition-all flex items-center justify-center gap-2"
            >
               <User className="w-4 h-4 text-accent" />
               <span className="text-xs font-bold text-text-primary uppercase tracking-widest">Профіль</span>
            </button>
          </div>
        </div>

        {/* Usage Limit Bar */}
        <button
          onClick={() => { hapticImpact('light'); toast(`Залишок: ${balance} / ${maxBalance} ⚡`, { id: 'limits' }) }}
          className="w-full bg-bg-secondary border border-border p-5 rounded-3xl shadow-sm active:scale-95 transition-all flex flex-col gap-3"
        >
           <div className="flex justify-between w-full items-end">
              <span className="text-xs font-bold text-text-secondary uppercase tracking-widest">Залишок ліміту</span>
              <span className="text-sm font-bold text-accent">{balance} / {maxBalance} ⚡</span>
           </div>
           <div className="w-full h-2.5 bg-bg-primary rounded-full overflow-hidden shadow-inner border border-border/50">
              <div 
                className="h-full bg-accent transition-all duration-500 rounded-full"
                style={{ width: `${limitPercent}%` }}
              />
           </div>
        </button>

        {/* HUGE Mic Button (Center) */}
        <div className="flex-1 flex items-center justify-center">
          <button
            onClick={async () => {
              hapticImpact('heavy')
              if (isRecording) {
                const blob = await stopRecording()
                if (blob) {
                  setVoiceBlobToProcess(blob)
                  setActiveTab('chat')
                }
              } else {
                startRecording()
              }
            }}
            className={
              'relative w-52 h-52 rounded-full flex flex-col items-center justify-center gap-3 transition-all duration-300 shadow-xl active:scale-95 ' +
              (isRecording 
                ? 'bg-danger text-white animate-pulse shadow-[0_0_40px_rgba(239,68,68,0.4)]'
                : 'bg-accent text-white hover:brightness-110 shadow-[0_0_30px_rgba(16,185,129,0.3)]')
            }
          >
            {isRecording && (
              <div className="absolute inset-0 rounded-full border-4 border-white/30 animate-ping opacity-20" />
            )}
            <Mic className={`w-14 h-14 ${isRecording ? 'animate-bounce' : ''}`} strokeWidth={2} />
            <span className="text-sm font-bold tracking-widest uppercase">
              {isRecording ? 'Слухаю...' : 'Діалог'}
            </span>
          </button>
        </div>

        {/* Bottom Row: News and Referral */}
        <div className="flex justify-between items-end pb-4 mt-auto gap-4">
           {/* News */}
           <button
            onClick={() => { hapticImpact('light'); toast('Новини незабаром!', { id: 'news' }) }}
            className="flex-1 h-16 bg-bg-secondary border border-border px-4 py-3 rounded-2xl shadow-sm active:scale-95 transition-all flex items-center justify-start gap-3"
           >
              <div className="w-10 h-10 rounded-full bg-accent/10 flex items-center justify-center shrink-0">
                <Newspaper className="w-5 h-5 text-accent" />
              </div>
              <span className="text-xs font-bold text-text-primary uppercase tracking-widest">Новини</span>
           </button>

           {/* Referral */}
           <button
            onClick={handleReferral}
            className="flex-1 h-16 bg-bg-secondary border border-border px-4 py-3 rounded-2xl shadow-sm active:scale-95 transition-all flex items-center justify-start gap-3"
           >
              <div className="w-10 h-10 rounded-full bg-accent/10 flex items-center justify-center shrink-0">
                <Gift className="w-5 h-5 text-accent" />
              </div>
              <span className="text-xs font-bold text-text-primary uppercase tracking-widest">Бонуси</span>
           </button>
        </div>

      </div>

      {/* Modals */}
      {showAddToHome && <AddToHomeScreen onClose={() => setShowAddToHome(false)} />}
    </>
  )
}
