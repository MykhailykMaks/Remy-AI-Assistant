import React, { useState, useRef, useEffect } from 'react'
import { ArrowLeft, ArrowUp, X, Mic, AudioLines, Square, Sparkles } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useUser } from '@/hooks/useUser'
import { useAudioRecorder } from '@/hooks/useAudioRecorder'
import { api } from '@/api/client'
import { reservePercent } from '@/design'
import { Firefly } from './ui/Firefly'
import toast from 'react-hot-toast'
import { isAxiosError } from 'axios'

function chatError(error: unknown, voice = false) {
  const status = isAxiosError(error) ? error.response?.status : undefined
  if (status === 401 || status === 403) return 'Відкрий Remy заново з Telegram, щоб оновити сесію.'
  if (status === 413) return 'Запис завеликий. Надішли коротше голосове.'
  if (status === 429 && isAxiosError(error)) {
    const detail = error.response?.data?.detail
    return typeof detail === 'string' ? detail : 'Забагато запитів. Спробуй пізніше.'
  }
  if (voice && (status === 400 || status === 503)) {
    return 'Не вдалося обробити аудіо. Спробуй записати ще раз.'
  }
  return 'Remy не відповідає. Перед повтором перевір, чи збереглася нотатка.'
}

interface ChatMessage {
  id: string
  text: string
  isUser: boolean
  timestamp: Date
  voice?: boolean
  complexity?: string
}

export const ChatScreen: React.FC = () => {
  const { user, refreshUser } = useUser()
  const { setActiveTab, voiceBlobToProcess, setVoiceBlobToProcess, chatMessages, setChatMessages } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()
  const meter = useRef<HTMLDivElement>(null)
  const reserve = user ? reservePercent(user.neuron_balance, user.plan) : null
  const { isRecording, isRequesting, startRecording, stopRecording } = useAudioRecorder(meter)
  
  // Initialize greeting only if empty
  useEffect(() => {
    if (!user) return
    if (chatMessages.length === 0 || (chatMessages.length === 1 && chatMessages[0].id === 'greeting' &&
      chatMessages[0].slot !== user.character_slot)) {
      setChatMessages([
        {
          id: 'greeting',
          slot: user.character_slot,
          text: user?.character_slot === 'official' 
            ? 'Вітаю! Чим можу допомогти?' 
            : user?.character_slot === 'surzhyk' 
              ? 'Здоров, шо там?' 
              : 'Я тут. Що розрулюємо?',
          isUser: false,
          timestamp: new Date()
        }
      ])
    }
  }, [user?.character_slot, chatMessages.length, setChatMessages])

  const messages = chatMessages;
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const charSlot = user?.character_slot || 'itasist'
  const charName = user?.character_custom_name || (charSlot === 'itasist' ? 'Кент' : charSlot === 'official' ? 'Асистент' : 'Бро')

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, isLoading])

  useEffect(() => {
    // Claim the pending recording once, even if React replays this effect.
    if (voiceBlobToProcess && !isLoading && useAppStore.getState().voiceBlobToProcess === voiceBlobToProcess) {
      setVoiceBlobToProcess(null)
      void handleVoiceSend(voiceBlobToProcess)
    }
  }, [voiceBlobToProcess])

  const handleVoiceSend = async (audioBlob: Blob) => {
    setIsLoading(true)
    hapticImpact('light')

    try {
      const res = await api.sendVoiceMessage(audioBlob)
      
      // Додаємо розпізнаний текст юзера
      const userMsg: ChatMessage = {
        id: Date.now().toString() + '_user',
        text: res.transcript,
        voice: true,
        isUser: true,
        timestamp: new Date()
      }
      
      // Додаємо відповідь бота
      const botMsg: ChatMessage = {
        id: Date.now().toString() + '_bot',
        text: res.reply,
        isUser: false,
        timestamp: new Date(),
        complexity: res.complexity
      }
      
      setChatMessages((prev: ChatMessage[]) => [...prev, userMsg, botMsg])
      hapticNotification('success')
      refreshUser()
      
    } catch (err) {
      toast.error(chatError(err, true))
      hapticNotification('error')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSend = async () => {
    if (!input.trim() || isLoading || isRequesting || isRecording) return

    const userText = input.trim()
    setInput('')
    
    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      text: userText,
      isUser: true,
      timestamp: new Date()
    }
    
    setChatMessages((prev: ChatMessage[]) => [...prev, userMsg])
    setIsLoading(true)
    hapticImpact('light')

    try {
      const res = await api.sendMessage(userText)
      
      const botMsg: ChatMessage = {
        id: Date.now().toString() + '_bot',
        text: res.reply,
        isUser: false,
        timestamp: new Date(),
        complexity: res.complexity
      }
      
      setChatMessages((prev: ChatMessage[]) => [...prev, botMsg])
      hapticNotification('success')
      refreshUser()
      
    } catch (err) {
      setInput((current) => current || userText)
      setChatMessages((prev: ChatMessage[]) => prev.filter((message) => message.id !== userMsg.id))
      toast.error(chatError(err))
      hapticNotification('error')
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleMicClick = async () => {
    hapticImpact('light')
    if (isRecording) {
      const blob = await stopRecording()
      if (blob) {
        handleVoiceSend(blob)
      }
    } else {
      void startRecording()
    }
  }

  return (
    <div className="remy-chat" ref={meter}>
      <header>
        <button aria-label="Повернутися на головну" onClick={() => { hapticImpact('light'); setActiveTab('main') }}>
          <ArrowLeft size={21}/>
        </button>
        <Firefly />
        <div className="min-w-0 flex-1">
          <h2>Remy</h2>
          <p className="truncate">{isRecording ? 'Слухаю' : isLoading ? 'Думаю…' : charName}</p>
        </div>
        <span className="chat-reserve" aria-label="Запас на сьогодні">
          <Sparkles size={15}/>{reserve === null ? '∞' : reserve + '%'}
        </span>
      </header>
      <div className="conversation" role="log" aria-label="Діалог з Remy">
        {messages.map(msg => (
          <article key={msg.id} className={msg.isUser ? 'sent' : 'reply'}>
            {msg.voice && <small><AudioLines size={16}/> Голосовий запит</small>}
            <p>{msg.text}</p>
            <time>{msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</time>
          </article>
        ))}
        {isLoading && <article className="reply"><small><Sparkles size={15}/> Remy думає…</small></article>}
        <div ref={messagesEndRef} />
      </div>
      <div className="composer">
        {isRecording ? (
          <div className="voice-monitor">
            <button type="button" aria-label="Скасувати запис" onClick={() => void stopRecording()}>
              <X size={18} />
            </button>
            Запис іде
            <span aria-hidden="true">{[8,14,22,12,25,18,9,15,8].map((height,i) =>
              <i key={i} style={{height}} />)}</span>
          </div>
        ) : (
          <textarea autoFocus={!voiceBlobToProcess && !isLoading} aria-label="Повідомлення" value={input} rows={1}
            onChange={e => setInput(e.target.value)} onKeyDown={handleKeyDown}
            placeholder={isRequesting ? 'Доступ до мікрофона…' : 'Напиши Remy…'}
            disabled={isRequesting} />
        )}
        {input.trim() && !isRecording ? (
          <button onClick={handleSend} disabled={isLoading || isRequesting} aria-label="Надіслати">
            <ArrowUp size={22}/>
          </button>
        ) : (
          <button onClick={handleMicClick} disabled={isRequesting || (isLoading && !isRecording)}
            aria-label={isRequesting ? 'Доступ до мікрофона' : isRecording ? 'Завершити запис' : 'Записати голос'}>
            {isRecording ? <Square size={17} fill="currentColor"/> : <Mic size={20}/>}
          </button>
        )}
      </div>
    </div>
  )
}
