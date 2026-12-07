import request from './request'

export interface Persona {
  id: number
  persona_code: string
  persona_name: string
  description?: string
  is_vip_only: boolean
  sort_no: number
}

export interface Voice {
  id: number
  voice_code: string
  voice_name: string
  gender: string
  is_vip_only: boolean
  sort_no: number
  sample_url?: string
}

export interface PlanPoint {
  id: number
  stage: string
  seq: number
  point_name: string
  source: string
  status: number
}

export interface StageProgress {
  stage: string
  stage_name: string
  planned_count: number
  actual_count: number
  follow_up_count: number
  status: number
}

export interface Question {
  id: number
  session_id: number
  stage: string
  seq: number
  stage_seq: number
  parent_question_id?: number
  round_no: number
  content: string
  exam_point?: string
  source: string
  asked_at?: string
}

export interface CreateSessionIn {
  resume_id: number
  job_target_id?: number
  persona_code: string
  difficulty: string
  voice_code: string
  client_info?: any
  focus_dimensions?: string[]
  source_report_id?: number
}

export interface Session {
  id: number
  session_no: string
  user_id: number
  resume_id: number
  job_target_id?: number
  persona_code: string
  difficulty: string
  voice_code: string
  status: number
  current_stage: string
  plan_question_count: number
  question_count: number
  answered_count: number
  total_duration_ms: number
  started_at?: string
  ended_at?: string
  stages: StageProgress[]
  plan_points: PlanPoint[]
  first_question?: Question
}

export interface SpeechFeatures {
  duration_ms?: number
  first_response_ms?: number
  word_count?: number
  speech_rate?: number
  pause_count?: number
  max_pause_ms?: number
  filler_word_count?: number
}

export interface SubmitAnswerIn {
  question_id: number
  transcript?: string
  input_mode?: string
  audio_url?: string
  audio_size?: number
  features?: SpeechFeatures
}

export interface NextQuestionOut {
  action: string
  question?: Question
  stage?: string
  stage_name?: string
  session_status: number
  progress: StageProgress[]
  plan_points: PlanPoint[]
  report_id?: number
  reason?: string
}

export const listPersonas = () => request.get('/interview/personas')
export const listVoices = () => request.get('/interview/voices')
export const createSession = (data: CreateSessionIn) =>
  request.post<Session>('/interview/sessions', data)
export const getSession = (id: number) =>
  request.get<Session>(`/interview/sessions/${id}`)
export const nextQuestion = (id: number) =>
  request.post<NextQuestionOut>(`/interview/sessions/${id}/next`)
export const submitAnswer = (id: number, data: SubmitAnswerIn) =>
  request.post<NextQuestionOut>(`/interview/sessions/${id}/answer`, data)
export const finishSession = (id: number) =>
  request.post(`/interview/sessions/${id}/finish`)
export const uploadAudio = (id: number, file: File, question_id: number, chunk_index = 0) => {
  const form = new FormData()
  form.append('file', file)
  form.append('question_id', String(question_id))
  form.append('chunk_index', String(chunk_index))
  return request.post(`/interview/sessions/${id}/audio`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
