<template>
  <div style="height: 100vh">
    <div class="iv-layout">
      <!-- ============ 左侧：阶段与考察点 ============ -->
      <aside class="iv-side">
        <div class="iv-side-head">
          <div class="row-between">
            <span class="t-sm strong">AI 模拟面试</span>
            <span class="badge badge-brand">{{ difficultyText }}</span>
          </div>
          <div class="t-xs dim mt8">
            {{ interviewStore.session ? `场次 ${interviewStore.session.session_no} · 预计 ${interviewStore.session.plan_question_count} 题` : '面试计划加载中…' }}
          </div>
        </div>
        <div class="iv-side-scroll">
          <div class="t-xs dim mb12" style="letter-spacing: .5px; font-weight: 600">面试阶段</div>

          <div
            v-for="(s, i) in stages"
            :key="s.stage"
            class="stage-item"
            :class="{ done: s.status === 2, active: s.status === 1 }"
          >
            <div class="stage-dot">{{ s.status === 2 ? '✓' : i + 1 }}</div>
            <div>
              <div class="stage-name">{{ s.stage_name || s.stage }}</div>
              <div class="stage-meta">
                {{ s.status === 0 ? `待开始 · ${s.planned_count} 题` : `已答 ${s.actual_count}/${s.planned_count} 题` }}
              </div>
            </div>
          </div>

          <div class="sep"></div>
          <div class="row-between mb8">
            <span class="t-xs dim" style="letter-spacing: .5px; font-weight: 600">本场考察点</span>
            <span class="t-xs dim">{{ coveredCount }} / {{ planPoints.length }} 已覆盖</span>
          </div>
          <div v-for="(p, i) in planPoints" :key="p.id ?? i" class="kp-item" :class="{ done: p.status >= 1 }">
            <span class="kp-ic">{{ p.status >= 1 ? '✓' : '○' }}</span>
            <span>{{ p.point_name }}</span>
          </div>

          <div class="notice mt16" style="font-size: 12px; flex-direction: column; gap: 6px; align-items: flex-start">
            <div><b>提示</b></div>
            <div>回答里带具体数据和个人动作，能显著降低被追问的概率；文字作答支持 Ctrl + Enter 快速提交。</div>
          </div>
        </div>
      </aside>

      <!-- ============ 主区 ============ -->
      <div class="iv-main">
        <!-- 顶栏 -->
        <div class="iv-topbar">
          <span class="iv-timer">
            <span class="rec" :class="{ off: ended }"></span>
            <span class="mono">{{ timerText }}</span>
          </span>
          <span class="t-sm muted">已答 {{ answeredCount }} 题<template v-if="totalQuestionCount"> · 共 {{ totalQuestionCount }} 题</template></span>
          <div class="topbar-right">
            <div class="iv-mode-toggle">
              <button :class="{ active: inputMode === 'text' }" @click="setInputMode('text')">⌨ 文字</button>
              <button :class="{ active: inputMode === 'voice' }" @click="setInputMode('voice')">🎙 语音</button>
            </div>
            <button class="btn btn-sm" @click="toggleTts">{{ ttsEnabled ? '🔊' : '🔇' }}</button>
            <button class="btn btn-sm btn-danger" :disabled="ended || finishing" @click="endModalVisible = true">结束面试</button>
          </div>
        </div>

        <!-- 对话区 -->
        <div ref="chatEl" class="iv-chat">
          <div class="iv-chat-inner">
            <div v-if="pageLoading" class="empty" style="padding: 80px 0">
              <div class="ic">◌</div>
              <p>正在进入面试间…</p>
            </div>

            <template v-else>
              <div v-for="(m, i) in messages" :key="i" class="msg" :class="{ me: m.role === 'me' }">
                <div class="msg-avatar" :class="m.role === 'me' ? 'me' : 'ai'">{{ m.role === 'me' ? '我' : 'AI' }}</div>
                <div class="msg-body">
                  <div class="msg-name">
                    {{ m.role === 'me' ? '你' : 'AI 面试官' }}
                    <span v-if="m.role === 'ai'" class="t-xs dim">· {{ m.stageName || m.stage }}</span>
                    <span v-if="m.role === 'ai' && m.roundNo && m.roundNo > 1" class="chip chip-warn">第 {{ m.roundNo }} 轮追问</span>
                  </div>
                  <div class="bubble" style="white-space: pre-wrap">{{ m.content }}</div>
                  <button v-if="m.role === 'ai'" class="btn-play" @click="replayAi(m.content)">🔊 播放</button>
                </div>
              </div>

              <!-- 思考中 -->
              <div v-if="interviewStore.isProcessing" class="msg">
                <div class="msg-avatar ai">AI</div>
                <div class="msg-body">
                  <div class="msg-name">AI 面试官</div>
                  <div class="bubble row" style="gap: 8px">
                    <span class="thinking-spin" style="display: inline-block"></span>
                    <span>正在思考你的回答…</span>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </div>

        <!-- 底部作答区 -->
        <div class="iv-footer">
          <div class="iv-footer-inner">
            <div class="state-line">
              <span class="state-dot" :class="stateDotClass"></span>
              <span class="thinking-spin" v-if="interviewStore.isProcessing" style="display: inline-block"></span>
              <span>{{ stateText }}</span>
            </div>

            <!-- 语音录音控制条 -->
            <div v-if="inputMode === 'voice'" class="iv-voice-bar">
              <button
                class="mic-btn"
                :class="{ recording: isRecording }"
                :disabled="ended || interviewStore.isProcessing || !asrSupported"
                @click="toggleRecording"
              >
                {{ isRecording ? '⏹' : '🎙' }}
              </button>
              <span class="rec-status">{{ recordingStatus }}</span>
              <div v-if="isRecording" class="live-wave">
                <i v-for="(h, i) in waveBars" :key="i" :style="{ height: h + 'px' }"></i>
              </div>
            </div>

            <div class="iv-textmode">
              <textarea
                v-model="transcript"
                rows="2"
                :placeholder="inputMode === 'voice' ? '语音识别结果（可编辑后提交）…' : '用文字作答…（Ctrl + Enter 提交）'"
                :disabled="interviewStore.isProcessing || ended || pageLoading"
                @keydown="onKeydown"
              ></textarea>
              <button
                class="btn btn-primary"
                :disabled="!transcript.trim() || interviewStore.isProcessing || ended"
                @click="handleSubmit"
              >
                {{ interviewStore.isProcessing ? '提交中…' : '确认回答完毕' }}
              </button>
            </div>

            <div class="row" style="gap: 10px">
              <button class="btn btn-sm" :disabled="!transcript || interviewStore.isProcessing || ended" @click="transcript = ''">清空重写</button>
            </div>

            <div class="iv-hint">
              {{ inputMode === 'voice'
                ? '点击麦克风开始说话，识别结果可编辑，写完后点「确认回答完毕」'
                : '写完后点「确认回答完毕」进入下一题 · 单次作答请尽量结构完整' }}
            </div>
          </div>
        </div>

        <!-- 结束确认弹窗 -->
        <div v-if="endModalVisible" class="modal-mask" @click.self="endModalVisible = false">
          <div class="modal">
            <div class="modal-head"><h3>结束本场面试？</h3></div>
            <div class="modal-body">
              <div class="notice warn mb12">
                <span class="ic">⚠</span>
                <div>结束后将直接生成评估报告。未作答的题目会记为空缺，<b>无法回到本场继续补答</b>。</div>
              </div>
              <div class="t-sm muted">当前已答 {{ answeredCount }} 题 · 用时 {{ timerText }}</div>
            </div>
            <div class="modal-foot">
              <button class="btn" :disabled="finishing" @click="endModalVisible = false">继续面试</button>
              <button class="btn btn-danger" :disabled="finishing" @click="handleFinish">
                {{ finishing ? '正在生成报告…' : '结束并生成报告' }}
              </button>
            </div>
          </div>
        </div>

        <!-- 结束遮罩 -->
        <div v-if="ended" class="iv-ended">
          <div class="iv-ended-card">
            <div class="iv-ended-ic">✓</div>
            <h3>本场面试已结束</h3>
            <p class="t-sm muted">已停止作答，评估报告已生成</p>
            <div class="row" style="gap: 10px; justify-content: center; margin-top: 18px">
              <button class="btn btn-primary" @click="goReport">查看评估报告</button>
              <button class="btn" @click="router.push('/setup')">再练一场</button>
            </div>
          </div>
        </div>

        <!-- 加载失败遮罩 -->
        <div v-if="loadError" class="iv-ended">
          <div class="iv-ended-card">
            <div class="iv-ended-ic" style="background: var(--warn-50); color: var(--warn-600)">◉</div>
            <h3>面试加载失败</h3>
            <p class="t-sm muted">面试不存在、已结束，或网络异常。</p>
            <div class="row" style="gap: 10px; justify-content: center; margin-top: 18px">
              <button class="btn btn-primary" @click="router.push('/setup')">去发起面试</button>
              <button class="btn" @click="router.push('/home')">返回首页</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from '@/utils/ui'
import { useInterviewStore } from '@/stores/interview'
import { getSession, submitAnswer, finishSession } from '@/api/interview'
import type { Question, StageProgress, PlanPoint } from '@/api/interview'
import { speak, stopSpeaking, SpeechRecognizer } from '@/utils/speech'

interface ChatMsg {
  role: 'ai' | 'me'
  content: string
  stage?: string
  stageName?: string
  roundNo?: number
}

const route = useRoute()
const router = useRouter()
const interviewStore = useInterviewStore()

const sessionId = computed(() => Number(route.params.id))
const transcript = ref('')
const pageLoading = ref(true)
const loadError = ref(false)
const finishing = ref(false)
const endModalVisible = ref(false)
const ended = ref(false)
const reportId = ref<number | null>(null)

const messages = ref<ChatMsg[]>([])
const chatEl = ref<HTMLElement | null>(null)

/* 声波动画数据 */
const waveBars = [10, 18, 26, 14, 22, 28, 16, 24, 12, 20, 26, 15, 21, 27, 13, 18]

/* 语音交互状态 */
const inputMode = ref<'text' | 'voice'>('text')
const ttsEnabled = ref(true)
const isRecording = ref(false)
const recordingStartedAt = ref<number | null>(null)
const recognizer = ref<SpeechRecognizer | null>(null)
const asrSupported = ref(false)
const recordingStatus = ref('')

/* ---------------- 计时器 ---------------- */
const elapsedSec = ref(0)
let timerHandle: ReturnType<typeof setInterval> | null = null

function pad(n: number) {
  return String(n).padStart(2, '0')
}
const timerText = computed(() => {
  const s = elapsedSec.value
  const m = Math.floor(s / 60)
  if (m >= 60) return `${pad(Math.floor(m / 60))}:${pad(m % 60)}:${pad(s % 60)}`
  return `${pad(m)}:${pad(s % 60)}`
})

function startTimer(startedAt?: string) {
  if (startedAt) {
    const base = new Date(startedAt).getTime()
    if (!Number.isNaN(base)) {
      elapsedSec.value = Math.max(0, Math.floor((Date.now() - base) / 1000))
    }
  }
  stopTimer()
  timerHandle = setInterval(() => {
    if (!ended.value) elapsedSec.value += 1
  }, 1000)
}

function stopTimer() {
  if (timerHandle) {
    clearInterval(timerHandle)
    timerHandle = null
  }
}

/* ---------------- 会话数据派生 ---------------- */
const stages = computed<StageProgress[]>(() => interviewStore.session?.stages || [])
const planPoints = computed<PlanPoint[]>(() => interviewStore.session?.plan_points || [])
const coveredCount = computed(() => planPoints.value.filter((p) => p.status >= 1).length)
const answeredCount = computed(() => messages.value.filter((m) => m.role === 'me').length)
const totalQuestionCount = computed(() => interviewStore.session?.plan_question_count || 0)

const difficultyText = computed(() => {
  const d = interviewStore.session?.difficulty
  if (d === 'junior') return '初级'
  if (d === 'senior') return '高级'
  if (d === 'mid') return '中级'
  return d ? d : '面试'
})

function stageNameOf(stage?: string) {
  if (!stage) return ''
  const found = stages.value.find((s) => s.stage === stage)
  return found?.stage_name || stage
}

const stateDotClass = computed(() => {
  if (ended.value) return ''
  if (interviewStore.isProcessing) return 'thinking'
  return 'listening'
})

const stateText = computed(() => {
  if (ended.value) return '本场面试已结束'
  if (interviewStore.isProcessing) return '面试官正在思考…'
  const q = interviewStore.currentQuestion
  if (q) return `轮到你作答 · ${stageNameOf(q.stage)} 第 ${q.stage_seq} 题`
  return '等待面试官提问…'
})

/* ---------------- 消息追加与滚动 ---------------- */
function pushAi(q: Question) {
  messages.value.push({
    role: 'ai',
    content: q.content,
    stage: q.stage,
    stageName: stageNameOf(q.stage),
    roundNo: q.round_no,
  })
  // AI 面试官语音播放
  if (ttsEnabled.value) {
    const voiceCode = interviewStore.session?.voice_code || 'female_warm'
    speak(q.content, voiceCode)
  }
}

function scrollToBottom() {
  nextTick(() => {
    const el = chatEl.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

watch(
  () => [messages.value.length, interviewStore.isProcessing],
  () => scrollToBottom()
)

/* ---------------- 作答提交 ---------------- */
function onKeydown(e: KeyboardEvent) {
  if (e.ctrlKey || e.metaKey) {
    e.preventDefault()
    handleSubmit()
  }
}

/* ---------------- 语音交互 ---------------- */
function setInputMode(mode: 'text' | 'voice') {
  if (inputMode.value === mode) return
  // 切换前清理
  if (isRecording.value) {
    recognizer.value?.stop()
    isRecording.value = false
  }
  stopSpeaking()
  inputMode.value = mode
  if (mode === 'voice' && !asrSupported.value) {
    toast('当前浏览器不支持语音识别，请使用 Chrome 或 Edge')
    inputMode.value = 'text'
  }
}

function toggleTts() {
  ttsEnabled.value = !ttsEnabled.value
  if (!ttsEnabled.value) stopSpeaking()
  toast(ttsEnabled.value ? 'AI 语音播放已开启' : 'AI 语音播放已关闭')
}

function replayAi(text: string) {
  const voiceCode = interviewStore.session?.voice_code || 'female_warm'
  speak(text, voiceCode)
}

function toggleRecording() {
  if (!recognizer.value || !asrSupported.value) {
    toast('当前浏览器不支持语音识别')
    return
  }
  if (isRecording.value) {
    recognizer.value.stop()
    isRecording.value = false
    recordingStatus.value = '录音已停止'
  } else {
    // 录音前停止 AI 语音播放，避免被录入
    stopSpeaking()
    transcript.value = ''
    recordingStartedAt.value = Date.now()
    recognizer.value.start()
    isRecording.value = true
    recordingStatus.value = '正在聆听…'
  }
}

function initRecognizer() {
  recognizer.value = new SpeechRecognizer({
    onResult: (text: string) => {
      transcript.value = text
    },
    onError: (msg: string) => {
      isRecording.value = false
      recordingStatus.value = ''
      toast(msg)
    },
    onEnd: () => {
      isRecording.value = false
      if (recordingStatus.value === '正在聆听…') {
        recordingStatus.value = ''
      }
    },
  })
  asrSupported.value = recognizer.value.isSupported
}

async function handleSubmit() {
  const q = interviewStore.currentQuestion
  if (!q) {
    toast('当前没有可回答的问题')
    return
  }
  if (!transcript.value.trim()) {
    toast('请先输入你的回答')
    return
  }
  // 提交前停止录音
  if (isRecording.value) {
    recognizer.value?.stop()
    isRecording.value = false
  }
  const answerText = transcript.value
  // 语音模式带上录音时长（供后端追问决策与评分）
  const voiceDuration =
    inputMode.value === 'voice' && recordingStartedAt.value
      ? Math.max(1000, Date.now() - recordingStartedAt.value)
      : 0
  recordingStartedAt.value = null
  interviewStore.isProcessing = true
  try {
    const out = (await submitAnswer(sessionId.value, {
      question_id: q.id,
      transcript: answerText,
      input_mode: inputMode.value === 'voice' ? 'voice' : 'text',
      features: voiceDuration ? { duration_ms: voiceDuration } : undefined,
    })) as any
    interviewStore.setAnswer(q.id, answerText)
    messages.value.push({ role: 'me', content: answerText })
    transcript.value = ''

    interviewStore.applyNextQuestion(out)

    if (out.action === 'finish') {
      ended.value = true
      reportId.value = out.report_id ?? null
      stopTimer()
      toast('面试已结束，报告已生成')
      return
    }

    if (out.question) {
      pushAi(out.question as Question)
      if (out.action === 'follow_up') {
        toast('面试官基于你的回答发起了追问')
      }
    }
  } catch {
    // 错误已在 request 拦截器统一提示
  } finally {
    interviewStore.isProcessing = false
  }
}

/* ---------------- 结束面试 ---------------- */
async function handleFinish() {
  finishing.value = true
  try {
    const r: any = await finishSession(sessionId.value)
    if (r?.report_id) {
      reportId.value = r.report_id
    }
    endModalVisible.value = false
    ended.value = true
    stopTimer()
    toast('面试已结束，报告生成中')
  } catch {
    // 错误已在 request 拦截器统一提示
  } finally {
    finishing.value = false
  }
}

function goReport() {
  // report_id 由结束接口返回；未拿到时提示稍后到报告列表查看，避免用场次 ID 误跳 404
  if (!reportId.value) {
    toast('报告生成中，请稍后在“面试报告”页查看')
    router.push('/report')
    return
  }
  router.push(`/report/${reportId.value}`)
}

/* ---------------- 初始化加载 ---------------- */
onMounted(async () => {
  initRecognizer()
  if (!sessionId.value) {
    toast('缺少面试 ID')
    router.push('/home')
    return
  }
  try {
    const session: any = await getSession(sessionId.value)
    interviewStore.setSession(session)
    if (session?.first_question) {
      pushAi(session.first_question as Question)
    }
    startTimer(session?.started_at)
  } catch {
    loadError.value = true
  } finally {
    pageLoading.value = false
  }
})

onBeforeUnmount(() => {
  stopTimer()
  stopSpeaking()
  recognizer.value?.stop()
})
</script>

<style scoped>
/* 模式切换按钮组 */
.iv-mode-toggle {
  display: inline-flex;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid var(--border-color, #e8e8e8);
}
.iv-mode-toggle button {
  padding: 4px 12px;
  font-size: 12px;
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-secondary, #999);
  transition: all .2s;
}
.iv-mode-toggle button.active {
  background: var(--primary-color, #4f46e5);
  color: #fff;
}
.iv-mode-toggle button:hover:not(.active) {
  background: var(--bg-hover, #f5f5f5);
}

/* AI 消息播放按钮 */
.btn-play {
  margin-top: 6px;
  padding: 2px 10px;
  font-size: 12px;
  border: 1px solid var(--border-color, #e8e8e8);
  border-radius: 6px;
  background: transparent;
  cursor: pointer;
  color: var(--text-secondary, #888);
  transition: all .2s;
}
.btn-play:hover {
  background: var(--primary-50, #eef2ff);
  border-color: var(--primary-color, #4f46e5);
  color: var(--primary-color, #4f46e5);
}

/* 语音录音控制条 */
.iv-voice-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
}
.iv-voice-bar .mic-btn {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: none;
  font-size: 20px;
  background: var(--primary-color, #4f46e5);
  color: #fff;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all .2s;
}
.iv-voice-bar .mic-btn:disabled {
  opacity: .4;
  cursor: not-allowed;
}
.iv-voice-bar .mic-btn.recording {
  background: #ef4444;
  animation: mic-pulse 1.5s infinite;
}
.iv-voice-bar .rec-status {
  font-size: 13px;
  color: var(--text-secondary, #999);
}

/* 录音脉冲动画 */
@keyframes mic-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239, 68, 68, .4); }
  50% { box-shadow: 0 0 0 10px rgba(239, 68, 68, 0); }
}

/* 声波动画 */
.iv-voice-bar .live-wave {
  display: flex;
  align-items: center;
  gap: 3px;
  height: 28px;
}
.iv-voice-bar .live-wave i {
  display: block;
  width: 3px;
  border-radius: 2px;
  background: var(--primary-color, #4f46e5);
  animation: wave-bounce .8s ease-in-out infinite alternate;
}
.iv-voice-bar .live-wave i:nth-child(2n) { animation-delay: .1s; }
.iv-voice-bar .live-wave i:nth-child(3n) { animation-delay: .2s; }
.iv-voice-bar .live-wave i:nth-child(4n) { animation-delay: .3s; }
.iv-voice-bar .live-wave i:nth-child(5n) { animation-delay: .15s; }

@keyframes wave-bounce {
  from { height: 6px; }
  to { height: 24px; }
}
</style>
