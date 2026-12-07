import request from './request'

export interface QuestionBank {
  id: number
  job_title: string
  industry?: string
  stage: string
  question_type: string
  difficulty: string
  content: string
  exam_point?: string
  answer_hint?: string
  tags?: string
  hot_score: number
}

export interface ExperiencePost {
  id: number
  title: string
  company_name?: string
  job_title?: string
  industry?: string
  summary?: string
  content: string
  tags?: string
  view_count: number
  like_count: number
  published_at?: string
}

export interface KnowledgeArticle {
  id: number
  title: string
  category: string
  dimension_code?: string
  summary?: string
  content: string
  tags?: string
  read_minutes?: number
  view_count: number
  published_at?: string
}

export const listQuestions = (params: {
  job_title?: string; stage?: string; difficulty?: string;
  page?: number; page_size?: number
}) => request.get('/content/questions', { params })

export const listPosts = (params: {
  keyword?: string; page?: number; page_size?: number
}) => request.get('/content/posts', { params })

export const listArticles = (params: {
  category?: string; dimension?: string; keyword?: string;
  page?: number; page_size?: number
}) => request.get('/content/articles', { params })
