import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Session, Question, NextQuestionOut } from '@/api/interview'

export const useInterviewStore = defineStore('interview', () => {
  const session = ref<Session | null>(null)
  const currentQuestion = ref<Question | null>(null)
  const sessionStatus = ref<number>(1)
  const answers = ref<Record<number, string>>({})  // question_id -> transcript
  const isProcessing = ref(false)

  function setSession(s: Session) {
    session.value = s
    sessionStatus.value = s.status
    currentQuestion.value = s.first_question || null
  }

  function applyNextQuestion(out: NextQuestionOut) {
    if (out.question) {
      currentQuestion.value = out.question
    }
    sessionStatus.value = out.session_status
    if (session.value) {
      session.value.current_stage = out.stage || session.value.current_stage
      session.value.stages = out.progress
      session.value.plan_points = out.plan_points
      if (out.action === 'finish') {
        session.value.status = 2
        session.value.ended_at = new Date().toISOString()
      }
    }
  }

  function setAnswer(questionId: number, transcript: string) {
    answers.value[questionId] = transcript
  }

  function reset() {
    session.value = null
    currentQuestion.value = null
    sessionStatus.value = 1
    answers.value = {}
    isProcessing.value = false
  }

  return {
    session, currentQuestion, sessionStatus, answers, isProcessing,
    setSession, applyNextQuestion, setAnswer, reset,
  }
})
