import { AxiosError, type AxiosAdapter } from 'axios'
import type { Character, Integration, Note, User } from '@/types'

let profile: User = {
  id: 'preview',
  telegram_id: null,
  username: null,
  full_name: 'Remy Preview',
  plan: 'free',
  character_slot: 'official',
  character_custom_name: null,
  neuron_balance: 72,
  referral_code: null,
  has_byok: false,
}

const notes: Note[] = [
  { id: 'weekend', title: 'Ідеї на вихідні', content: 'Записати ідеї для наступної поїздки.\n\nПідібрати маршрут і зберегти місця, куди хочеться зайти.', tags: ['поїздка'], created_at: '2026-01-03T12:00:00Z', updated_at: '2026-01-03T12:00:00Z' },
  { id: 'trip', title: 'Що взяти в дорогу', content: 'Зарядка, блокнот і пляшка води.', tags: [], created_at: '2026-01-02T12:00:00Z', updated_at: '2026-01-02T12:00:00Z' },
  { id: 'project', title: 'Чернетка для проєкту', content: 'Накидати ідеї для першого знайомства з Remy.', tags: [], created_at: '2026-01-01T12:00:00Z', updated_at: '2026-01-01T12:00:00Z' },
]

const characters: Character[] = [
  { slot: 'itasist', default_name: 'Техно', emoji: '', description: 'Коротко і невимушено.', voice_id: null },
  { slot: 'official', default_name: 'Асистент', emoji: '', description: 'Спокійно і чітко.', voice_id: null },
  { slot: 'surzhyk', default_name: 'Бро', emoji: '', description: 'Теплий розмовний стиль.', voice_id: null },
]

const integrations: Integration[] = [
  { provider_id: 'notes', display_name: 'Нотатки', icon: '📝', description: 'Зберігати сказане як нотатки', is_premium_only: false, default_settings: {}, is_enabled: true, user_settings: {}, status: { is_connected: true } },
  { provider_id: 'weather', display_name: 'Погода', icon: '☀️', description: 'Дізнаватися прогноз голосом', is_premium_only: false, default_settings: {}, is_enabled: false, user_settings: {}, status: { is_connected: false } },
]

export const designPreviewAdapter: AxiosAdapter = async (config) => {
  const url = config.url ?? ''
  const method = config.method?.toLowerCase()
  const body = typeof config.data === 'string' ? JSON.parse(config.data) : config.data
  let data: unknown

  if (method === 'get' && url === '/users/me') data = profile
  else if (method === 'get' && url === '/users/characters') data = characters
  else if (method === 'get' && url === '/notes') {
    const offset = Number(config.params?.offset ?? 0)
    data = notes.slice(offset, offset + Number(config.params?.limit ?? 50))
  } else if (method === 'get' && url === '/reminders') data = []
  else if (method === 'get' && url === '/integrations') data = integrations
  else if (method === 'patch' && url === '/users/me/character') {
    profile = { ...profile, character_slot: body.slot, character_custom_name: body.custom_name ?? profile.character_custom_name }
    data = profile
  } else if (method === 'put' && url.startsWith('/integrations/')) {
    const integration = integrations.find((item) => url === `/integrations/${item.provider_id}`)
    if (!integration) throw new AxiosError('Unknown preview integration', AxiosError.ERR_BAD_REQUEST, config)
    integration.is_enabled = Boolean(body.is_enabled)
    integration.status = { is_connected: integration.is_enabled }
    data = integration
  } else if (method === 'post' && (url === '/chat' || url === '/chat/voice')) {
    const spent = Math.min(profile.neuron_balance, 12)
    profile = { ...profile, neuron_balance: profile.neuron_balance - spent }
    data = { reply: 'Це пробна відповідь для перевірки дизайну.', transcript: 'Пробний голосовий запит', neurons_spent: spent, complexity: 'simple' }
  } else {
    throw new AxiosError('This action requires a live Remy connection', AxiosError.ERR_BAD_REQUEST, config)
  }

  return { data, status: 200, statusText: 'OK', headers: {}, config }
}
