import request from './request'

export interface Plan {
  id: number
  plan_code: string
  plan_name: string
  duration_days: number
  price: number
  origin_price?: number
  discount_note?: string
  sort_no: number
  on_sale: boolean
}

export interface Quota {
  user_id: number
  is_vip: boolean
  free_total: number
  free_used: number
  remaining: number
  vip_expire_at?: string
}

export interface Order {
  id: number
  order_no: string
  plan_id: number
  order_type: string
  amount: number
  pay_amount: number
  pay_channel?: string
  status: number
  paid_at?: string
  created_at?: string
}

export interface Subscription {
  has_subscription?: boolean
  plan_id?: number
  start_at?: string
  expire_at?: string
  is_active?: boolean
}

export const listPlans = () => request.get<Plan[]>('/membership/plans')
export const createOrder = (plan_id: number, pay_channel = 'wechat') =>
  request.post('/membership/orders', { plan_id, pay_channel })
export const payCallback = (order_no: string, pay_channel: string, transaction_no?: string) =>
  request.post('/membership/pay/callback', {
    order_no, pay_channel,
    transaction_no: transaction_no || `PAY${Date.now()}`,
  })
export const listOrders = () => request.get<Order[]>('/membership/orders')
export const getSubscription = () => request.get<Subscription>('/membership/subscription')
