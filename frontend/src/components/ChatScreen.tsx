import React, { useState, useRef, useEffect } from 'react'
import { ArrowLeft, Send, Mic, Sparkles } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'
import { useTelegram } from '@/hooks/useTelegram'
import { useUser } from '@/hooks/useUser'
import { useAudioRecorder } from '@/hooks/useAudioRecorder'
import { api } from '@/api/client'
import toast from 'react-hot-toast'

interface ChatMessage {
  id: string
  text: string
  isUser: boolean
  timestamp: Date
  complexity?: string
}

export const ChatScreen: React.FC = () => {
  const { user, refreshUser } = useUser()
  const { setActiveTab, voiceBlobToProcess, setVoiceBlobToProcess, chatMessages, setChatMessages } = useAppStore()
  const { hapticImpact, hapticNotification } = useTelegram()
  const { isRecording, startRecording, stopRecording } = useAudioRecorder()
  
  // Initialize greeting only if empty
  useEffect(() => {
    if (chatMessages.length === 0) {
      setChatMessages([
        {
          id: 'greeting',
          text: user?.character_slot === 'official' 
            ? 'Вітаю! Чим можу допомогти?' 
            : user?.character_slot === 'surzhyk' 
              ? 'Здоров, шо там?' 
              : 'Привіт! Кажи що треба, я зроблю.',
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

  // Process voice blob passed from MainTab
  useEffect(() => {
    if (voiceBlobToProcess && !isLoading) {
      handleVoiceSend(voiceBlobToProcess)
      setVoiceBlobToProcess(null)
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
      console.error(err)
      toast.error('Помилка обробки голосу')
      hapticNotification('error')
    } finally {
      setIsLoading(false)
    }
  }

  const handleSend = async () => {
    if (!input.trim() || isLoading) return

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
      console.error(err)
      toast.error('Помилка з\'єднання')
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
      startRecording()
    }
  }

  return (
    <div className="flex flex-col h-full bg-bg-primary animate-fade-in">
      {/* Header */}
      <header className="flex items-center px-4 py-3 bg-[#16132a] border-b border-white/5 sticky top-0 z-10 shadow-sm">
        <button 
          onClick={() => { hapticImpact('light'); setActiveTab('main') }}
          className="p-2 -ml-2 rounded-full hover:bg-white/10 transition-colors"
        >
          <ArrowLeft className="w-5 h-5 text-white/80" />
        </button>
        
        <div className="ml-3 flex-1">
          <h2 className="text-[15px] font-bold text-white leading-tight">{charName}</h2>
          <div className="flex items-center gap-1.5 mt-0.5">
            <div className="w-1.5 h-1.5 rounded-full bg-green-500 animate-pulse" />
            <span className="text-[11px] text-white/50">Online</span>
          </div>
        </div>
        
        <div className="flex items-center gap-1.5 bg-accent/10 border border-accent/20 px-2.5 py-1 rounded-full">
          <Sparkles className="w-3 h-3 text-accent" />
          <span className="text-[11px] font-bold text-accent">{user?.neuron_balance ?? 0}</span>
        </div>
      </header>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-5">
        {messages.map((msg) => (
          <div 
            key={msg.id} 
            className={`flex ${msg.isUser ? 'justify-end' : 'justify-start'}`}
          >
            <div 
              className={`max-w-[85%] rounded-2xl px-4 py-2.5 shadow-sm
                ${msg.isUser 
                  ? 'bg-accent text-white rounded-tr-sm' 
                  : 'bg-[#1e1b38] border border-white/5 text-white/90 rounded-tl-sm'
                }
              `}
            >
              <p className="text-[15px] whitespace-pre-wrap leading-relaxed">{msg.text}</p>
              
              <div className={`flex items-center justify-end gap-2 mt-1.5 
                ${msg.isUser ? 'text-white/60' : 'text-white/40'}`}
              >
                {!msg.isUser && msg.complexity && (
                  <span className="text-[9px] uppercase tracking-wider font-semibold opacity-70">
                    {msg.complexity}
                  </span>
                )}
                <span className="text-[10px]">
                  {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </span>
              </div>
            </div>
          </div>
        ))}

        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-[#1e1b38] border border-white/5 rounded-2xl rounded-tl-sm px-4 py-3 flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 rounded-full bg-accent/60 animate-bounce" style={{ animationDelay: '0ms' }} />
              <div className="w-1.5 h-1.5 rounded-full bg-accent/60 animate-bounce" style={{ animationDelay: '150ms' }} />
              <div className="w-1.5 h-1.5 rounded-full bg-accent/60 animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
          </div>
        )}
        
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="p-3 bg-bg-primary/80 backdrop-blur-md border-t border-white/5">
        <div className={`flex items-end gap-2 bg-[#16132a] border border-white/10 rounded-3xl p-1.5 pr-2 shadow-inner transition-colors ${isRecording ? 'border-danger/50 shadow-[0_0_15px_rgba(239,68,68,0.2)]' : ''}`}>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isRecording ? "Говоріть..." : "Запитай щось..."}
            disabled={isRecording}
            className="flex-1 bg-transparent text-white placeholder-white/30 px-3 py-2.5 max-h-[120px] resize-none outline-none text-[15px] leading-relaxed disabled:opacity-50"
            rows={1}
            style={{ minHeight: '44px' }}
          />
          
          {input.trim() && !isRecording ? (
            <button 
              onClick={handleSend}
              disabled={isLoading}
              className="w-10 h-10 rounded-full bg-accent flex flex-shrink-0 items-center justify-center text-white shadow-lg active:scale-90 transition-transform disabled:opacity-50"
            >
              <Send className="w-4 h-4 ml-0.5" />
            </button>
          ) : (
            <button 
              onClick={handleMicClick}
              disabled={isLoading && !isRecording}
              className={`w-10 h-10 rounded-full flex flex-shrink-0 items-center justify-center shadow-lg active:scale-90 transition-all ${
                isRecording 
                  ? 'bg-danger text-white animate-pulse' 
                  : 'bg-white/5 text-white/50 hover:bg-white/10 hover:text-white/80'
              } disabled:opacity-50`}
            >
              <Mic className="w-5 h-5" />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
