import { create } from 'zustand'
import type { User, Note, Reminder, Integration } from '@/types'

interface AppState {
  // User
  user: User | null
  setUser: (user: User | null) => void

  // Notes
  notes: Note[]
  setNotes: (notes: Note[]) => void
  addNote: (note: Note) => void
  removeNote: (id: string) => void

  // Reminders
  reminders: Reminder[]
  setReminders: (reminders: Reminder[]) => void
  addReminder: (reminder: Reminder) => void
  removeReminder: (id: string) => void

  // Integrations
  integrations: Integration[]
  setIntegrations: (integrations: Integration[]) => void

  // UI
  theme: 'dark' | 'light'
  setTheme: (theme: 'dark' | 'light') => void
  activeTab: string
  setActiveTab: (tab: string) => void
  activeNoteId: string | null
  openNote: (id: string) => void
  isLoading: boolean
  setIsLoading: (loading: boolean) => void
  
  // Voice
  voiceBlobToProcess: Blob | null
  setVoiceBlobToProcess: (blob: Blob | null) => void

  // Chat
  chatMessages: any[]
  setChatMessages: (messagesOrUpdater: any[] | ((prev: any[]) => any[])) => void
}

export const useAppStore = create<AppState>((set) => ({
  // User
  user: null,
  setUser: (user) => set({ user }),

  // Notes
  notes: [],
  setNotes: (notes) => set({ notes }),
  addNote: (note) => set((s) => ({ notes: [note, ...s.notes] })),
  removeNote: (id) => set((s) => ({ notes: s.notes.filter((n) => n.id !== id) })),

  // Reminders
  reminders: [],
  setReminders: (reminders) => set({ reminders }),
  addReminder: (reminder) =>
    set((s) => ({
      reminders: [...s.reminders, reminder].sort(
        (a, b) => new Date(a.remind_at).getTime() - new Date(b.remind_at).getTime(),
      ),
    })),
  removeReminder: (id) =>
    set((s) => ({ reminders: s.reminders.filter((r) => r.id !== id) })),

  // Integrations
  integrations: [],
  setIntegrations: (integrations) => set({ integrations }),

  // UI
  theme: document.documentElement.classList.contains('dark') ? 'dark' : 'light',
  setTheme: (theme) => set({ theme }),
  activeTab: 'main',
  setActiveTab: (activeTab) => set({ activeTab, activeNoteId: null }),
  activeNoteId: null,
  openNote: (activeNoteId) => set({ activeTab: 'notes', activeNoteId }),
  isLoading: false,
  setIsLoading: (isLoading) => set({ isLoading }),
  
  // Voice
  voiceBlobToProcess: null,
  setVoiceBlobToProcess: (blob) => set({ voiceBlobToProcess: blob }),

  // Chat
  chatMessages: [],
  setChatMessages: (messagesOrUpdater) => set((state) => ({
    chatMessages: typeof messagesOrUpdater === 'function' 
      ? messagesOrUpdater(state.chatMessages) 
      : messagesOrUpdater
  })),
}))
