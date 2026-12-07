# 面试界面语音交互改造方案

## Context

用户反馈面试界面交互体验差：AI 面试官只能文字提问、用户只能文字作答，与真实面试差距大。需要：
1. AI 面试官问题语音输出（不同人设不同音色）
2. 用户可语音输入作答
3. 一键切换文字/语音输入模式

项目已有完整的 TTS/ASR 适配层骨架（`backend/app/adapters/tts/`、`asr/`），MockTTS 注释明确设计意图为"前端用浏览器 Web Speech API 朗读"。数据库 `interview_session` 已保存 `persona_code` 和 `voice_code`，`SessionOut` 已返回到前端。前端 `SubmitAnswerIn` 已预留 `input_mode`/`audio_url`/`features` 字段。因此**无需后端改动**，纯前端实现。

## 方案：浏览器 Web Speech API

- **TTS**：`window.speechSynthesis` — 将 AI 问题文字转为语音播放，按 `voice_code` 映射不同 pitch/rate
- **ASR**：`window.SpeechRecognition` — 实时识别用户语音为文字，填入可编辑 textarea
- **切换**：footer 区加文字/语音模式切换按钮，两种模式共享 textarea，语音识别结果可编辑后提交

## 实施步骤

### 步骤 1：新建 `frontend/src/utils/speech.ts`

TTS + ASR 工具函数，仅此一个新文件。

**TTS 部分：**
```typescript
// voice_code → pitch/rate 映射（4种音色差异化）
const VOICE_CONFIG: Record<string, { rate: number; pitch: number }> = {
  female_warm:  { rate: 0.95, pitch: 1.0 },   // 温暖女声
  male_prof:    { rate: 1.0,  pitch: 0.8 },   // 专业男声
  female_crisp: { rate: 1.05, pitch: 1.15 },  // 干练女声
  male_youth:   { rate: 1.1,  pitch: 0.9 },   // 活力男声
}

export function speak(text: string, voiceCode: string): void   // 播放语音
export function stopSpeaking(): void                            // 停止播放
export function isSpeaking(): boolean                          // 是否播放中
```

- 用 `speechSynthesis.speak(new SpeechSynthesisUtterance(text))` 播放
- 按配置设置 `rate`/`pitch`，优先选 `zh-CN` 语音
- 提供 `stopSpeaking()` 在切换/卸载时清理

**ASR 部分：**
```typescript
export class SpeechRecognizer {
  constructor(opts: { onResult: (text: string, isFinal: boolean) => void; onError: (msg: string) => void })
  get isSupported(): boolean     // 浏览器是否支持
  start(): void                  // 开始识别
  stop(): void                   // 停止识别
}
```

- 封装 `webkitSpeechRecognition`/`SpeechRecognition`
- `lang='zh-CN'`，`interimResults=true`，`continuous=true`
- `onResult` 回调实时更新文字（interim + final）
- 不支持时 `isSupported=false`，前端降级提示

### 步骤 2：修改 `frontend/src/views/interview/Interview.vue`

#### 2a. template 改动

**顶栏**（约 L59-L62）：
- 将 `<span class="badge badge-brand badge-dot">文字作答模式</span>` 替换为模式切换按钮组：
```html
<div class="iv-mode-toggle">
  <button :class="{active: inputMode==='text'}" @click="setInputMode('text')">⌨ 文字</button>
  <button :class="{active: inputMode==='voice'}" @click="setInputMode('voice')">🎙 语音</button>
</div>
<button class="btn btn-sm" @click="toggleTts">{{ ttsEnabled ? '🔊' : '🔇' }}</button>
```

**AI 消息气泡**（约 L82）：
- 在 `.bubble` 后加播放按钮：
```html
<button v-if="m.role==='ai'" class="btn-play" @click="replayAi(m.content)">🔊</button>
```

**底部作答区**（约 L101-L143）：
- 语音模式下显示录音控制条（替代原装饰性 mic-wrap）：
```html
<div v-if="inputMode==='voice'" class="iv-voice-bar">
  <button class="mic-btn" :class="{recording: isRecording}" @click="toggleRecording">
    {{ isRecording ? '⏹' : '🎙' }}
  </button>
  <span>{{ recordingStatus }}</span>
  <div class="live-wave" v-if="isRecording"><i v-for="..."/></div>
</div>
```
- textarea 共享，placeholder 随模式切换
- 保留提交/清空按钮不变

#### 2b. script 改动

**新增导入与状态：**
```typescript
import { speak, stopSpeaking, SpeechRecognizer } from '@/utils/speech'

const inputMode = ref<'text'|'voice'>('text')
const ttsEnabled = ref(true)
const isRecording = ref(false)
const recognizer = ref<SpeechRecognizer | null>(null)
```

**`pushAi` 函数增加 TTS 播放：**
```typescript
function pushAi(q: Question) {
  messages.value.push({ role: 'ai', content: q.content, ... })
  if (ttsEnabled.value) {
    const voiceCode = interviewStore.session?.voice_code || 'female_warm'
    speak(q.content, voiceCode)
  }
}
```

**新增函数：**
- `setInputMode(mode)` — 切换模式，停止 TTS/ASR
- `toggleTts()` — 开关 AI 语音播放
- `replayAi(text)` — 重播某条 AI 消息
- `toggleRecording()` — 开始/停止语音识别
  - start: `recognizer.start()`，实时更新 `transcript`
  - stop: `recognizer.stop()`
- `onKeydown` — 语音模式下也支持 Ctrl+Enter 提交

**`handleSubmit` 微调：**
- `input_mode` 改为动态值：`inputMode.value === 'voice' ? 'voice' : 'text'`

**`onBeforeUnmount`：**
- 增加清理：`stopSpeaking()` + `recognizer?.stop()`

#### 2c. style 改动

在 Interview.vue 末尾新增 `<style scoped>` 块，样式：
- `.iv-mode-toggle` — 按钮组（pill 样式）
- `.btn-play` — AI 消息播放按钮（小图标）
- `.iv-voice-bar` — 语音控制条
- `.mic-btn.recording` — 录音中脉冲动画
- `.live-wave i` — 动态声波条

### 步骤 3：验证

1. 启动前端 `npm run dev`
2. 进入面试页面，确认 AI 问题自动语音播放
3. 点击 🔇 按钮关闭/开启 TTS
4. 点击 AI 消息旁 🔊 按钮重播
5. 切换到"语音"模式，点击麦克风开始说话
6. 确认识别文字实时出现在 textarea
7. 停止录音，可编辑文字后提交
8. 在文字/语音模式间自由切换，不中断面试流程
9. `npm run build` 确认无编译错误

## 涉及文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `frontend/src/utils/speech.ts` | 新建 | TTS + ASR 工具函数 |
| `frontend/src/views/interview/Interview.vue` | 修改 | 集成语音播放/识别/模式切换 |

## 注意事项

- Web Speech API 仅 Chrome/Edge 支持 ASR，不支持时语音模式降级提示
- TTS 在所有主流浏览器可用
- `voice_code` 来自 session 已有数据，无需额外请求
- 语音识别结果仍通过 `transcript` 文字提交，后端无需改动
