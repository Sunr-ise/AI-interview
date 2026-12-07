import request from './request'

export interface DimensionScore {
  dimension_code: string
  dimension_name: string
  score: number
  weight: number
  weighted_score: number
  evidence?: string
  comment?: string
}

export interface Annotation {
  id: number
  start_ms: number
  end_ms?: number
  annot_type: string
  polarity: number
  severity: number
  excerpt?: string
  comment: string
}

export interface QuestionReview {
  id: number
  question_id: number
  stage?: string
  score?: number
  hit_point?: string
  miss_point?: string
  comment: string
  is_highlight: boolean
  question_content: string
  question_exam_point?: string
  answer_transcript?: string
  answer_duration_ms: number
  answer_audio_url?: string
  answer_audio_purged: boolean
  annotations: Annotation[]
}

export interface AnswerReference {
  id: number
  answer_id: number
  original_excerpt?: string
  optimized_answer: string
  explanation?: string
  is_vip_only: boolean
  question_content: string
}

export interface MatchItem {
  id: number
  require_name: string
  require_type: string
  match_status: string
  importance: number
  evidence?: string
  advice?: string
}

export interface Suggestion {
  id: number
  seq: number
  dimension_code?: string
  title: string
  content: string
  priority: number
  action_type?: string
}

export interface Report {
  id: number
  report_no: string
  session_id: number
  job_target_id?: number
  total_score?: number
  grade?: string
  match_rate?: number
  summary?: string
  strength_note?: string
  weakness_note?: string
  status: number
  retry_count: number
  fail_reason?: string
  generated_at?: string
  dimension_scores: DimensionScore[]
  question_reviews: QuestionReview[]
  references: AnswerReference[]
  match_items: MatchItem[]
  suggestions: Suggestion[]
}

export interface ReportListItem {
  id: number
  report_no: string
  session_id: number
  total_score?: number
  grade?: string
  match_rate?: number
  summary?: string
  status: number
  generated_at?: string
  created_at?: string
}

export const getReport = (id: number) => request.get<Report>(`/report/${id}`)
export const listReports = (page = 1, page_size = 20) =>
  request.get<{ total: number; list: ReportListItem[] }>('/report', {
    params: { page, page_size },
  })
export const retryReport = (id: number) =>
  request.post(`/report/${id}/retry`)
export const shareReport = (id: number) =>
  request.post(`/report/${id}/share`)
export const getSharedReport = (token: string) =>
  request.get<Report>(`/report/share/${token}`)
export const exportReport = (id: number) =>
  request.post(`/report/${id}/export`)
