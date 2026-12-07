import request from './request'

export interface UserOut {
  id: number
  nickname: string
  avatar_url: string
  role: string
  job_status?: string
  target_industry?: string
  is_vip: boolean
  vip_expire_at?: string
}

export interface TokenOut {
  token: string
  token_type: string
  user: UserOut
}

export interface SendCodeIn {
  phone: string
  biz_type: 'login' | 'register' | 'reset'
}

export interface RegisterIn {
  phone: string
  password: string
  code: string
  nickname?: string
  consent_recording: boolean
  consent_resume_process: boolean
}

export interface LoginIn {
  phone: string
  password: string
}

// 发送验证码
export const sendSms = (data: SendCodeIn) =>
  request.post('/auth/sms/send', data)

// 注册
export const register = (data: RegisterIn) =>
  request.post<TokenOut>('/auth/register', data)

// 登录
export const login = (data: LoginIn) =>
  request.post<TokenOut>('/auth/login', data)

// 当前用户
export const getMe = () =>
  request.get<TokenOut>('/auth/me')

// 管理员登录
export const adminLogin = (data: { username: string; password: string }) =>
  request.post('/auth/admin/login', data)
