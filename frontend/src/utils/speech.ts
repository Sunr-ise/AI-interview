/**
 * 语音工具：TTS（文字转语音）+ ASR（语音转文字）
 * 基于浏览器 Web Speech API，无需后端服务
 */

/* ================ TTS ================ */

const VOICE_CONFIG: Record<string, { rate: number; pitch: number }> = {
  female_warm:  { rate: 0.95, pitch: 1.0 },
  male_prof:    { rate: 1.0,  pitch: 0.8 },
  female_crisp: { rate: 1.05, pitch: 1.15 },
  male_youth:   { rate: 1.1,  pitch: 0.9 },
}

let cachedVoices: SpeechSynthesisVoice[] = []

function loadVoices(): SpeechSynthesisVoice[] {
  if (typeof window === 'undefined' || !window.speechSynthesis) return []
  if (cachedVoices.length) return cachedVoices
  cachedVoices = window.speechSynthesis.getVoices()
  if (!cachedVoices.length) {
    // 部分浏览器异步加载，触发一次
    window.speechSynthesis.getVoices()
  }
  return cachedVoices
}

// 监听 voices 变化
if (typeof window !== 'undefined' && window.speechSynthesis) {
  window.speechSynthesis.onvoiceschanged = () => {
    cachedVoices = window.speechSynthesis.getVoices()
  }
}

function pickVoice(voiceCode: string): SpeechSynthesisVoice | null {
  const voices = loadVoices()
  if (!voices.length) return null
  // 优先中文语音
  const zhVoices = voices.filter((v) => v.lang.startsWith('zh'))
  const pool = zhVoices.length ? zhVoices : voices
  // 按性别关键词粗略匹配
  const cfg = VOICE_CONFIG[voiceCode]
  if (cfg) {
    const isMale = voiceCode.startsWith('male')
    const matched = pool.find((v) =>
      isMale
        ? /male|男/i.test(v.name)
        : /female|女/i.test(v.name)
    )
    if (matched) return matched
  }
  return pool[0]
}

export function speak(text: string, voiceCode: string = 'female_warm'): void {
  if (typeof window === 'undefined' || !window.speechSynthesis) return
  // 先停掉当前播放
  window.speechSynthesis.cancel()

  const utter = new SpeechSynthesisUtterance(text)
  const cfg = VOICE_CONFIG[voiceCode] || VOICE_CONFIG.female_warm
  utter.rate = cfg.rate
  utter.pitch = cfg.pitch
  utter.lang = 'zh-CN'

  const voice = pickVoice(voiceCode)
  if (voice) utter.voice = voice

  window.speechSynthesis.speak(utter)
}

export function stopSpeaking(): void {
  if (typeof window !== 'undefined' && window.speechSynthesis) {
    window.speechSynthesis.cancel()
  }
}

export function isSpeaking(): boolean {
  return typeof window !== 'undefined' && !!window.speechSynthesis && window.speechSynthesis.speaking
}

/* ================ ASR ================ */

interface SpeechRecognitionResult {
  transcript: string
  isFinal: boolean
}

interface RecognizerOpts {
  onResult: (text: string, isFinal: boolean) => void
  onError: (msg: string) => void
  onEnd?: () => void
}

export class SpeechRecognizer {
  private recognition: any = null
  private opts: RecognizerOpts
  private _running = false
  private _supported = false
  // 累积已确认文字
  private finalText = ''

  constructor(opts: RecognizerOpts) {
    this.opts = opts
    const SR =
      (typeof window !== 'undefined' && (window as any).SpeechRecognition) ||
      (typeof window !== 'undefined' && (window as any).webkitSpeechRecognition)
    if (SR) {
      this._supported = true
      this.recognition = new SR()
      this.recognition.lang = 'zh-CN'
      this.recognition.interimResults = true
      this.recognition.continuous = true

      this.recognition.onresult = (e: any) => {
        let interim = ''
        let finalChunk = ''
        for (let i = e.resultIndex; i < e.results.length; i++) {
          const transcript = e.results[i][0].transcript
          if (e.results[i].isFinal) {
            finalChunk += transcript
          } else {
            interim += transcript
          }
        }
        if (finalChunk) {
          this.finalText += finalChunk
          this.opts.onResult(this.finalText, true)
        }
        if (interim) {
          this.opts.onResult(this.finalText + interim, false)
        }
      }

      this.recognition.onerror = (e: any) => {
        this._running = false
        const msgs: Record<string, string> = {
          'no-speech': '未检测到语音，请重试',
          'audio-capture': '麦克风无法访问',
          'not-allowed': '麦克风权限被拒绝',
          'network': '网络错误',
        }
        this.opts.onError(msgs[e.error] || `识别错误: ${e.error}`)
      }

      this.recognition.onend = () => {
        this._running = false
        this.opts.onEnd?.()
      }
    }
  }

  get isSupported(): boolean {
    return this._supported
  }

  get isRunning(): boolean {
    return this._running
  }

  start(): void {
    if (!this._supported || this._running) return
    this.finalText = ''
    try {
      this.recognition.start()
      this._running = true
    } catch {
      // 重复 start 可能抛异常，忽略
    }
  }

  stop(): void {
    if (!this._supported || !this._running) return
    try {
      this.recognition.stop()
    } catch {
      // 忽略
    }
    this._running = false
  }
}
