import request from './request'

export interface JobSkillReq {
  id?: number
  require_name: string
  require_type: string
  importance: number
  sort_no?: number
}

export interface JobTarget {
  id: number
  user_id: number
  job_title: string
  company_name?: string
  industry?: string
  city?: string
  salary_range?: string
  experience_req?: string
  education_req?: string
  jd_raw?: string
  source: string
  created_at?: string
  requirements: JobSkillReq[]
}

export interface JobListItem {
  id: number
  job_title: string
  company_name?: string
  industry?: string
  city?: string
  created_at?: string
}

export const listJobs = () => request.get<JobListItem[]>('/job')
export const createJob = (data: Omit<JobTarget, 'id' | 'user_id' | 'created_at'>) =>
  request.post<JobTarget>('/job', data)
export const getJob = (id: number) => request.get<JobTarget>(`/job/${id}`)
export const updateJob = (id: number, data: Omit<JobTarget, 'id' | 'user_id' | 'created_at'>) =>
  request.put<JobTarget>(`/job/${id}`, data)
export const deleteJob = (id: number) => request.delete(`/job/${id}`)
export const parseJd = (jd_text: string) =>
  request.post('/job/parse-jd', null, { params: { jd_text } })
