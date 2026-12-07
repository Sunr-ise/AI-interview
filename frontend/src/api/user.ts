import request from './request'
import type { UserOut } from './auth'

export interface Message {
  id: number
  msg_type: string
  title: string
  content?: string
  biz_type?: string
  biz_id?: number
  is_read: boolean
  created_at: string
}

export interface Consent {
  consent_type: string
  granted: boolean
  policy_ver: string
  grant_at?: string
  revoke_at?: string
}

export const getProfile = () =>
  request.get<{ id: number; nickname: string; avatar_url: string; role: string;
               is_vip: boolean; vip_expire_at?: string; consents: Consent[] }>('/user/profile')

export const updateProfile = (data: Partial<{
  nickname: string; avatar_url: string; job_status: string;
  target_industry: string; birth_year: number
}>) => request.put('/user/profile', data)

export const getQuota = () => request.get('/user/quota')

export const listMessages = (page = 1, page_size = 20) =>
  request.get<{ total: number; list: Message[] }>('/user/messages', {
    params: { page, page_size },
  })

export const readMessage = (id: number) =>
  request.post(`/user/messages/${id}/read`)

export const getUnreadCount = () =>
  request.get<{ count: number }>('/user/messages/unread-count')

export const getConsents = () =>
  request.get<Consent[]>('/compliance/consents')

export const updateConsent = (consent_type: string, granted: boolean) =>
  request.put(`/compliance/consents/${consent_type}`, { granted })

export const requestDeletion = (target_type: string, target_id?: number) =>
  request.post('/compliance/deletion', { target_type, target_id })

export const cancelDeletion = (task_id: number) =>
  request.post(`/compliance/deletion/${task_id}/cancel`)

export const tts = (text: string, voice_code = 'female_warm') =>
  request.post('/tts', { text, voice_code })

export const uploadFile = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return request.post('/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
