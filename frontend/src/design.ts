import type { Note, Plan } from './types'

const DAILY_ALLOWANCE: Record<Exclude<Plan, 'byok'>, number> = {
  free: 100,
  plus: 500,
  pro: 2000,
  premium: 2000,
}

export function reservePercent(balance: number, plan: Plan): number | null {
  if (plan === 'byok') return null
  const allowance = DAILY_ALLOWANCE[plan] ?? DAILY_ALLOWANCE.free
  const amount = Number.isFinite(balance) ? balance : 0
  return Math.max(0, Math.min(100, Math.round(amount * 100 / allowance)))
}

export function noteTitle(note: Note): string {
  return note.title?.trim() || note.content.trim().split('\n')[0]?.trim() || 'Без назви'
}
