import request from './request'

export interface Snapshot {
  id: number
  session_id: number
  report_id: number
  job_title?: string
  total_score: number
  dimension_json: Record<string, number>
  weakest_dim?: string
  snapshot_date: string
}

export interface SessionHistory {
  id: number
  session_no: string
  persona_code: string
  difficulty: string
  total_duration_ms: number
  started_at: string
  ended_at?: string
  status: number
  total_score?: number
  grade?: string
  job_title?: string
  question_count: number
  report_id?: number
}

export interface GrowthStat {
  total_sessions: number
  total_duration_ms: number
  avg_score?: number
  first_score?: number
  latest_score?: number
  improvement?: number
}

export const listSnapshots = (limit = 100) =>
  request.get<Snapshot[]>('/growth/snapshots', { params: { limit } })
export const listHistory = (limit = 100) =>
  request.get<SessionHistory[]>('/growth/history', { params: { limit } })
export const getStats = () => request.get<GrowthStat>('/growth/stats')
