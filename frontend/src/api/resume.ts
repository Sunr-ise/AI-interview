import request from './request'

export interface ResumeListItem {
  id: number
  resume_name: string
  file_type?: string
  parse_status: number
  is_default: boolean
  word_count?: number
  created_at?: string
}

export interface EducationItem {
  id?: number
  school_name: string
  major_name?: string
  degree?: string
  start_date?: string
  end_date?: string
  gpa?: string
  description?: string
  sort_no?: number
}

export interface ExperienceItem {
  id?: number
  company_name: string
  position_name?: string
  industry?: string
  start_date?: string
  end_date?: string
  is_internship?: boolean
  description?: string
  sort_no?: number
}

export interface ProjectItem {
  id?: number
  project_name: string
  role_name?: string
  start_date?: string
  end_date?: string
  tech_stack?: string
  description?: string
  my_contribution?: string
  result_metric?: string
  sort_no?: number
}

export interface SkillItem {
  id?: number
  skill_name: string
  proficiency?: string
  category?: string
  sort_no?: number
}

export interface AwardItem {
  id?: number
  award_name: string
  issuer?: string
  award_date?: string
  award_type?: string
  sort_no?: number
}

export interface ResumeDetail extends ResumeListItem {
  user_id: number
  file_url?: string
  is_corrected: boolean
  education: EducationItem[]
  experience: ExperienceItem[]
  project: ProjectItem[]
  skill: SkillItem[]
  award: AwardItem[]
}

export interface DiagnosisIssue {
  id: number
  section_type: string
  issue_type: string
  severity: number
  original_text?: string
  problem_desc: string
  suggestion?: string
  rewritten_text?: string
  is_vip_only: boolean
}

export interface Diagnosis {
  id: number
  resume_id: number
  total_score?: number
  completeness?: number
  match_score?: number
  expression?: number
  highlight_score?: number
  diagnosis_type: string
  summary?: string
  status: number
  issues: DiagnosisIssue[]
}

export const listResumes = () => request.get<ResumeListItem[]>('/resume')

export const uploadResume = (file: File, resume_name?: string) => {
  const form = new FormData()
  form.append('file', file)
  if (resume_name) form.append('resume_name', resume_name)
  return request.post<ResumeDetail>('/resume/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const getResume = (id: number) =>
  request.get<ResumeDetail>(`/resume/${id}`)

export const updateResume = (id: number, data: Partial<ResumeDetail>) =>
  request.put<ResumeDetail>(`/resume/${id}`, data)

export const setDefaultResume = (id: number) =>
  request.post(`/resume/${id}/set-default`)

export const deleteResume = (id: number) =>
  request.delete(`/resume/${id}`)

export const diagnoseResume = (id: number, job_target_id?: number) =>
  request.post<Diagnosis>(`/resume/${id}/diagnosis`, null, {
    params: job_target_id ? { job_target_id } : {},
  })
