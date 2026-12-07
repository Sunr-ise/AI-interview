<template>
  <div :class="{ 'share-page': isShareMode }">
    <div class="page-inner wide">
      <!-- 加载中 -->
      <div v-if="loading" class="card">
        <div class="empty">
          <div class="ic">◌</div>
          <p>报告加载中…</p>
        </div>
      </div>

      <!-- 加载失败 / 不存在 -->
      <div v-else-if="!report" class="card">
        <div class="empty">
          <div class="ic">⚠</div>
          <p>报告不存在或加载失败</p>
          <button class="btn btn-primary btn-sm mt12" @click="loadReport">↻ 重新加载</button>
        </div>
      </div>

      <!-- 生成中 / 生成失败 -->
      <div v-else-if="report.status !== 2" class="card">
        <div class="empty">
          <div class="ic">{{ report.status === 3 ? '⚠' : '◌' }}</div>
          <p>{{ report.status === 3 ? '报告生成失败' : '报告正在生成中，请稍候刷新查看' }}</p>
          <p v-if="report.status === 3 && report.fail_reason" class="t-sm muted mt8">
            失败原因：{{ report.fail_reason }}
          </p>
          <div class="row mt16" style="gap:8px;justify-content:center">
            <button class="btn btn-sm" :disabled="retrying" @click="loadReport">↻ 刷新状态</button>
            <button v-if="report.status === 3" class="btn btn-sm btn-primary" :disabled="retrying" @click="onRetry">
              {{ retrying ? '提交中…' : '↻ 重新生成' }}
            </button>
          </div>
        </div>
      </div>

      <!-- 报告正文 -->
      <template v-else>
        <!-- 顶部总分 -->
        <div class="card">
          <div class="card-body" style="padding:20px 22px">
            <div class="score-hero">
              <div class="score-ring-wrap">
                <svg viewBox="0 0 132 132" style="width:132px;height:132px">
                  <circle cx="66" cy="66" r="54" fill="none" stroke="var(--chart-track)" stroke-width="12" />
                  <circle
                    cx="66" cy="66" r="54" fill="none"
                    :stroke="ringColor" stroke-width="12" stroke-linecap="round"
                    :stroke-dasharray="ringC"
                    :stroke-dashoffset="ringOffset"
                    transform="rotate(-90 66 66)"
                  />
                </svg>
                <div class="score-ring-label">
                  <div class="v">{{ report.total_score ?? '—' }}</div>
                  <div class="l">等级 {{ report.grade || '—' }}</div>
                </div>
              </div>
              <div style="flex:1;min-width:0">
                <div class="row wrap" style="gap:10px">
                  <h3 style="font-size:18px">模拟面试评估报告</h3>
                  <span class="badge badge-brand">#{{ report.report_no || report.id }}</span>
                  <span v-if="report.generated_at" class="badge">{{ fmtMin(report.generated_at) }}</span>
                  <span v-if="isShareMode" class="badge badge-purple">◈ 分享视图</span>
                </div>
                <p class="muted mt8" style="font-size:13.5px;line-height:1.75">
                  {{ report.summary || '暂无总结' }}
                </p>
                <div class="row wrap mt12" style="gap:16px">
                  <span class="t-sm muted">题量 <b class="strong mono">{{ report.question_reviews.length }} 题</b></span>
                  <span v-if="report.match_rate != null" class="t-sm muted">
                    岗位匹配度 <b class="strong mono">{{ report.match_rate }}%</b>
                  </span>
                  <span class="t-sm muted">维度评分 <b class="strong mono">{{ report.dimension_scores.length }} 项</b></span>
                </div>
              </div>
              <div v-if="!isShareMode" style="display:flex;flex-direction:column;gap:8px;flex:0 0 auto">
                <button class="btn btn-primary" :disabled="training" @click="startFocusTraining()">
                  {{ training ? '创建中…' : '🎯 针对薄弱项再来一场' }}
                </button>
                <button class="btn" :disabled="exporting" @click="onExport">⇩ 导出 PDF</button>
                <button class="btn" :disabled="sharing" @click="onShare">⇪ 生成分享链接</button>
                <button class="btn btn-ghost" @click="router.push('/report')">← 返回列表</button>
              </div>
            </div>
          </div>
        </div>

        <!-- Tabs -->
        <div class="card mt16">
          <div style="padding:0 18px">
            <div class="tabs">
              <div class="tab" :class="{ active: tab === 'overview' }" @click="tab = 'overview'">能力总览</div>
              <div class="tab" :class="{ active: tab === 'replay' }" @click="tab = 'replay'">
                逐题回顾 <span class="badge">{{ report.question_reviews.length }}</span>
              </div>
              <div class="tab" :class="{ active: tab === 'match' }" @click="tab = 'match'">JD 匹配</div>
              <div class="tab" :class="{ active: tab === 'todo' }" @click="tab = 'todo'">
                改进清单 <span class="badge">{{ report.suggestions.length }}</span>
              </div>
            </div>
          </div>

          <!-- 能力总览 -->
          <div class="tab-panel card-body" :class="{ active: tab === 'overview' }">
            <div class="grid g-side-l">
              <div>
                <svg v-if="radarDims.length" class="chart" viewBox="0 0 320 300">
                  <polygon
                    v-for="g in [0.25, 0.5, 0.75, 1]" :key="g"
                    :points="rRing(g)" fill="none" stroke="var(--line)" stroke-width="1"
                  />
                  <line
                    v-for="(d, i) in radarDims" :key="'l' + i"
                    :x1="RC.cx" :y1="RC.cy"
                    :x2="rPt(i, 1).x" :y2="rPt(i, 1).y"
                    stroke="var(--line-soft)" stroke-width="1"
                  />
                  <polygon
                    :points="rData()" fill="var(--brand-fill)"
                    stroke="var(--brand-600)" stroke-width="2" stroke-linejoin="round"
                  />
                  <circle
                    v-for="(p, i) in rDataPts()" :key="'p' + i"
                    :cx="p.x" :cy="p.y" r="3.4"
                    fill="var(--surface-1)" stroke="var(--brand-600)" stroke-width="2"
                  />
                  <text
                    v-for="(d, i) in radarDims" :key="'t' + i"
                    :x="rLabel(i).x" :y="rLabel(i).y"
                    text-anchor="middle" dominant-baseline="middle"
                    font-size="12" fill="var(--ink-700)" font-weight="500"
                  >{{ d.dimension_name }} {{ d.score ?? '' }}</text>
                </svg>
                <div v-else class="empty" style="padding:40px 16px"><p>暂无维度评分</p></div>
                <div class="t-xs dim" style="text-align:center">六维能力雷达</div>
              </div>
              <div>
                <div class="dim-row" v-for="d in report.dimension_scores" :key="d.dimension_code">
                  <div class="dim-name">{{ d.dimension_name }}</div>
                  <div class="dim-weight">{{ d.weight ? d.weight + '%' : '' }}</div>
                  <div class="dim-bar">
                    <div class="bar" :class="scoreBar(d.score)"><i :style="{ width: (d.score ?? 0) + '%' }"></i></div>
                    <div v-if="d.comment" class="dim-comment">{{ d.comment }}</div>
                    <div v-if="d.evidence" class="evidence">证据：{{ d.evidence }}</div>
                  </div>
                  <div class="dim-score">{{ d.score ?? '—' }}</div>
                </div>
                <div v-if="!report.dimension_scores.length" class="empty" style="padding:40px 16px"><p>暂无维度评分</p></div>
              </div>
            </div>
          </div>

          <!-- 逐题回顾 -->
          <div class="tab-panel card-body" :class="{ active: tab === 'replay' }">
            <div v-if="!report.question_reviews.length" class="empty">
              <div class="ic">🎧</div>
              <p>暂无逐题回顾</p>
            </div>
            <template v-else>
              <div class="notice mb16" style="font-size:12.5px">
                <span class="ic">ⓘ</span>
                <div>音频到期后将自动清理，仅保留转写文本；时间轴标记对应回答中的亮点与问题点。</div>
              </div>

              <div class="qa-card" v-for="(q, i) in report.question_reviews" :key="q.id">
                <div class="qa-head">
                  <div class="row-between">
                    <div class="row" style="gap:8px">
                      <span class="badge badge-brand">{{ q.stage || ('Q' + (i + 1)) }}</span>
                      <span class="t-xs dim">第 {{ i + 1 }} 题 · 用时 {{ fmtMs(q.answer_duration_ms) }}</span>
                    </div>
                    <span class="badge" :class="q.score == null ? '' : (q.score >= 80 ? 'badge-ok' : q.score < 60 ? 'badge-danger' : 'badge-warn')">
                      得分 {{ q.score ?? '—' }}
                    </span>
                  </div>
                  <div class="qa-q mt8">{{ q.question_content }}</div>
                  <div v-if="q.question_exam_point" class="t-xs dim mt8">考察点：{{ q.question_exam_point }}</div>
                </div>
                <div class="qa-body">
                  <!-- 播放条 -->
                  <div class="player">
                    <button class="play-btn" @click="togglePlay(q, $event)">▶</button>
                    <div class="timeline">
                      <div class="timeline-track"></div>
                      <div class="timeline-fill" style="width:0%"></div>
                      <div
                        v-for="(a, ai) in (q.annotations || [])" :key="ai"
                        class="timeline-mark"
                        :class="a.polarity > 0 ? 'good' : a.polarity < 0 ? 'bad' : ''"
                        :style="{ left: markPos(a.start_ms, q.answer_duration_ms) + '%' }"
                        :data-tip="`${fmtMs(a.start_ms)} ${annotTypeText(a.annot_type)}：${a.comment}`"
                      ></div>
                    </div>
                    <span class="timeline-time">{{ fmtMs(q.answer_duration_ms) }}</span>
                    <span v-if="!q.answer_audio_url || q.answer_audio_purged" class="t-xs dim">音频已清理</span>
                  </div>

                  <!-- 转写 -->
                  <div v-if="q.answer_transcript" class="transcript">{{ q.answer_transcript }}</div>

                  <!-- 亮点 / 不足 -->
                  <div v-if="splitTags(q.hit_point).length" class="row wrap mt12" style="gap:6px">
                    <span class="t-xs strong">亮点</span>
                    <span v-for="(t, ti) in splitTags(q.hit_point)" :key="'h' + ti" class="chip chip-ok">✓ {{ t }}</span>
                  </div>
                  <div v-if="splitTags(q.miss_point).length" class="row wrap mt8" style="gap:6px">
                    <span class="t-xs strong">不足</span>
                    <span v-for="(t, ti) in splitTags(q.miss_point)" :key="'m' + ti" class="chip chip-danger">△ {{ t }}</span>
                  </div>

                  <!-- 点评 -->
                  <div v-if="q.comment" class="qa-review">
                    <div class="qr-ic">✓</div>
                    <div>
                      <div class="qr-t">你答得如何</div>
                      <div class="qr-c">{{ q.comment }}</div>
                    </div>
                  </div>

                  <!-- 语音标注 -->
                  <div v-if="q.annotations && q.annotations.length" class="mt12">
                    <div class="t-xs strong mb8">语音标注（{{ q.annotations.length }}）</div>
                    <div v-for="(a, ai) in q.annotations" :key="'an' + ai" class="t-xs" style="line-height:2">
                      <span class="mono dim">{{ fmtMs(a.start_ms) }}</span>
                      <span
                        class="badge"
                        :class="a.polarity > 0 ? 'badge-ok' : a.polarity < 0 ? 'badge-danger' : 'badge-warn'"
                        style="margin:0 6px"
                      >{{ annotTypeText(a.annot_type) }}</span>
                      <span class="muted">{{ a.comment }}</span>
                    </div>
                  </div>

                  <!-- AI 优化范例 -->
                  <template v-if="refOf(q)">
                    <div class="sep"></div>
                    <div class="t-sm strong mb8">
                      AI 优化范例
                      <span v-if="refOf(q)!.is_vip_only" class="badge badge-purple">★ 会员专享</span>
                    </div>
                    <div v-if="isRefLocked(refOf(q)!)" class="locked-mask">
                      <div class="lm-content">
                        <div class="compare">
                          <div class="compare-col before">
                            <div class="cc-head">你的回答</div>
                            <div class="cc-body">{{ refOf(q)!.original_excerpt || q.answer_transcript || '—' }}</div>
                          </div>
                          <div class="compare-col after">
                            <div class="cc-head">优化示范</div>
                            <div class="cc-body">{{ refOf(q)!.optimized_answer }}</div>
                          </div>
                        </div>
                      </div>
                      <div class="lm-overlay">
                        <div style="font-size:22px">🔒</div>
                        <div class="t-sm strong">VIP 专享范例</div>
                        <div class="t-xs muted">开通会员查看完整优化答案与解析</div>
                        <button v-if="!isShareMode" class="btn btn-sm btn-primary mt8" @click="router.push('/membership')">
                          去开通
                        </button>
                      </div>
                    </div>
                    <template v-else>
                      <div class="compare">
                        <div class="compare-col before">
                          <div class="cc-head">你的回答</div>
                          <div class="cc-body">{{ refOf(q)!.original_excerpt || q.answer_transcript || '—' }}</div>
                        </div>
                        <div class="compare-col after">
                          <div class="cc-head">✦ 优化示范</div>
                          <div class="cc-body">{{ refOf(q)!.optimized_answer }}</div>
                        </div>
                      </div>
                      <div v-if="refOf(q)!.explanation" class="compare-note">
                        <b>解析：</b>{{ refOf(q)!.explanation }}
                      </div>
                    </template>
                  </template>
                </div>
              </div>
            </template>
          </div>

          <!-- JD 匹配 -->
          <div class="tab-panel card-body" :class="{ active: tab === 'match' }">
            <div v-if="!report.match_items.length" class="empty">
              <div class="ic">◎</div>
              <p>暂无 JD 匹配数据</p>
            </div>
            <template v-else>
              <div class="row-between mb16">
                <div>
                  <div style="font-size:15px;font-weight:600">与目标岗位的综合匹配度</div>
                  <div class="t-sm muted">基于 JD 提取的 {{ report.match_items.length }} 项技能要求</div>
                </div>
                <div style="text-align:right">
                  <div style="font-size:32px;font-weight:700;color:var(--brand-600)" class="mono">
                    {{ report.match_rate ?? '—' }}<template v-if="report.match_rate != null">%</template>
                  </div>
                  <div class="t-xs dim">{{ matchedItems.length }} 项匹配 · {{ missingItems.length }} 项待补强</div>
                </div>
              </div>
              <div class="bar" style="height:8px"><i :style="{ width: (report.match_rate ?? 0) + '%' }"></i></div>

              <div class="grid g2 mt24">
                <div class="match-col" style="border-color:var(--ok-200);background:var(--ok-50)">
                  <h4 style="color:var(--ok-600)">✓ 已匹配（{{ matchedItems.length }}）</h4>
                  <div class="row wrap" style="gap:8px">
                    <span v-for="m in matchedItems" :key="m.id" class="chip chip-ok">{{ m.require_name }}</span>
                  </div>
                  <div v-if="report.strength_note" class="t-sm muted mt12">{{ report.strength_note }}</div>
                </div>
                <div class="match-col" style="border-color:var(--danger-200);background:var(--danger-50)">
                  <h4 style="color:var(--danger-600)">△ 待补强（{{ missingItems.length }}）</h4>
                  <div class="row wrap" style="gap:8px">
                    <span
                      v-for="m in missingItems" :key="m.id"
                      class="chip" :class="m.match_status === 'partial' ? 'chip-warn' : 'chip-danger'"
                    >{{ m.require_name }}</span>
                  </div>
                  <div v-if="report.weakness_note" class="t-sm muted mt12">{{ report.weakness_note }}</div>
                </div>
              </div>

              <div class="sep"></div>
              <div class="t-sm strong mb12">JD 技能逐项对照</div>
              <table class="table">
                <thead>
                  <tr><th>JD 技能要求</th><th>类型</th><th>重要性</th><th>面试证据</th><th>补强建议</th><th>结论</th></tr>
                </thead>
                <tbody>
                  <tr v-for="m in report.match_items" :key="m.id">
                    <td class="strong">{{ m.require_name }}</td>
                    <td><span class="chip">{{ requireTypeText(m.require_type) }}</span></td>
                    <td class="mono">{{ importanceText(m.importance) }}</td>
                    <td class="t-sm" style="color:var(--ink-600)">{{ m.evidence || '—' }}</td>
                    <td class="t-sm" style="color:var(--ink-600)">{{ m.advice || '—' }}</td>
                    <td><span class="badge" :class="matchBadge(m.match_status)">{{ matchStatusText(m.match_status) }}</span></td>
                  </tr>
                </tbody>
              </table>
            </template>
          </div>

          <!-- 改进清单 -->
          <div class="tab-panel card-body" :class="{ active: tab === 'todo' }">
            <div v-if="!sortedSuggestions.length" class="empty">
              <div class="ic">✓</div>
              <p>暂无改进建议</p>
            </div>
            <template v-else>
              <div class="notice mb16">
                <span class="ic">ⓘ</span>
                <div>按「提分效率 × 紧迫程度」排序，建议下次练习前完成前两条。</div>
              </div>
              <div class="todo-item" v-for="(s, i) in sortedSuggestions" :key="s.id">
                <div class="todo-no">{{ i + 1 }}</div>
                <div style="flex:1;min-width:0">
                  <div class="ti-t">
                    {{ s.title }}
                    <span class="badge" :class="priorityBadge(s.priority)">{{ priorityText(s.priority) }}</span>
                  </div>
                  <div class="ti-c">{{ s.content }}</div>
                </div>
                <button
                  v-if="!isShareMode && s.action_type === 'practice' && s.dimension_code"
                  class="btn btn-sm btn-primary"
                  style="flex:0 0 auto"
                  :disabled="training"
                  @click="startFocusTraining(s.dimension_code!)"
                >
                  针对此项再练一场 →
                </button>
              </div>
            </template>
          </div>
        </div>
      </template>
    </div>

    <!-- 分享弹窗 -->
    <div v-if="shareModalOpen" class="modal-mask" @click.self="shareModalOpen = false">
      <div class="modal">
        <div class="modal-head"><h3>分享报告</h3></div>
        <div class="modal-body">
          <p>任何人可通过此链接只读查看报告，链接有效期有限，请妥善保管。</p>
          <input class="input mt12" :value="shareUrl" readonly @click="copyShare" />
        </div>
        <div class="modal-foot">
          <button class="btn" @click="shareModalOpen = false">关闭</button>
          <button class="btn btn-primary" @click="copyShare">复制链接</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from '@/utils/ui'
import { useUserStore } from '@/stores/user'
import {
  getReport, getSharedReport, shareReport, exportReport, retryReport,
} from '@/api/report'
import type { Report, AnswerReference, QuestionReview } from '@/api/report'
import { createSession } from '@/api/interview'
import { listResumes } from '@/api/resume'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isShareMode = computed(() => route.path.startsWith('/share/'))

const loading = ref(true)
const sharing = ref(false)
const exporting = ref(false)
const retrying = ref(false)
const report = ref<Report | null>(null)

const tab = ref<'overview' | 'replay' | 'match' | 'todo'>('overview')

const shareModalOpen = ref(false)
const shareUrl = ref('')

/* ---------- 顶部环形总分 ---------- */
const RING_R = 54
const ringC = 2 * Math.PI * RING_R
const ringOffset = computed(() => {
  const s = report.value?.total_score
  if (s == null) return ringC
  return ringC * (1 - Math.min(100, Math.max(0, s)) / 100)
})
const ringColor = computed(() => {
  switch (report.value?.grade) {
    case 'A': return 'var(--ok-600)'
    case 'B': return 'var(--brand-600)'
    case 'C': return 'var(--warn-600)'
    case 'D': return 'var(--danger-600)'
    default: return 'var(--brand-600)'
  }
})

/* ---------- 六维雷达 ---------- */
const RC = { cx: 160, cy: 150, r: 92 }
const radarDims = computed(() => (report.value?.dimension_scores || []).slice(0, 6))

function rPt(i: number, ratio: number) {
  const n = radarDims.value.length || 1
  const ang = -Math.PI / 2 + (i * 2 * Math.PI) / n
  return {
    x: RC.cx + RC.r * ratio * Math.cos(ang),
    y: RC.cy + RC.r * ratio * Math.sin(ang),
  }
}
function rRing(ratio: number) {
  return radarDims.value.map((_, i) => {
    const p = rPt(i, ratio)
    return `${p.x},${p.y}`
  }).join(' ')
}
function rDataPts() {
  return radarDims.value.map((d, i) => rPt(i, Math.max(0.04, (d.score ?? 0) / 100)))
}
function rData() {
  return rDataPts().map((p) => `${p.x},${p.y}`).join(' ')
}
function rLabel(i: number) {
  const p = rPt(i, 1.2)
  return { x: Math.max(44, Math.min(276, p.x)), y: p.y }
}

/* ---------- JD 匹配 ---------- */
const matchedItems = computed(() =>
  (report.value?.match_items || []).filter((m) => m.match_status === 'matched'))
const missingItems = computed(() =>
  (report.value?.match_items || []).filter((m) => m.match_status !== 'matched'))

/* ---------- 改进清单 ---------- */
const sortedSuggestions = computed(() => {
  const list = [...(report.value?.suggestions || [])]
  return list.sort((a, b) => (a.priority - b.priority) || (a.seq - b.seq))
})

/* ---------- 针对性训练 ---------- */
const training = ref(false)

async function startFocusTraining(dimCode?: string) {
  if (training.value) return
  // 确定聚焦维度：指定 → 建议中 practice 项 → 最弱维度
  let focus = dimCode
  if (!focus) {
    const practice = sortedSuggestions.value.find((s) => s.action_type === 'practice' && s.dimension_code)
    focus = practice?.dimension_code
  }
  if (!focus && report.value?.dimension_scores?.length) {
    const weakest = [...report.value.dimension_scores].sort((a, b) => (a.score ?? 0) - (b.score ?? 0))[0]
    focus = weakest.dimension_code
  }
  if (!focus) {
    toast('暂无薄弱维度数据，无法发起专项训练')
    return
  }
  training.value = true
  try {
    const resumes: any = await listResumes()
    const list = Array.isArray(resumes) ? resumes : resumes?.list || []
    if (!list.length) {
      toast('请先上传简历，再开始针对性训练')
      router.push('/resume')
      return
    }
    const session: any = await createSession({
      resume_id: list[0].id,
      job_target_id: report.value?.job_target_id ?? undefined,
      persona_code: 'guide',
      difficulty: 'junior',
      voice_code: 'female_warm',
      focus_dimensions: [focus],
      source_report_id: report.value?.id,
    })
    const sid = session?.id
    if (sid) {
      toast('专项训练场次已创建，开始针对练习吧')
      router.push(`/interview/${sid}`)
    } else {
      toast('创建训练场次失败，请重试')
    }
  } catch (e: any) {
    toast(e?.message || '创建训练场次失败，请重试')
  } finally {
    training.value = false
  }
}

/* ---------- 工具函数 ---------- */
function scoreBar(score?: number) {
  if (score == null) return ''
  if (score >= 75) return 'ok'
  if (score >= 65) return ''
  return 'danger'
}

function matchBadge(status: string) {
  switch (status) {
    case 'matched': return 'badge-ok'
    case 'partial': return 'badge-warn'
    case 'missing': return 'badge-danger'
    default: return ''
  }
}
function matchStatusText(status: string) {
  switch (status) {
    case 'matched': return '已命中'
    case 'partial': return '部分匹配'
    case 'missing': return '待补强'
    default: return status
  }
}
function requireTypeText(t: string) {
  const map: Record<string, string> = {
    skill: '技能', knowledge: '知识', experience: '经验',
    project: '项目', quality: '素养', trait: '特质', certification: '证书',
  }
  return map[t] || t
}
function importanceText(n: number) {
  if (!n) return '—'
  return '★'.repeat(Math.min(5, n))
}

function priorityBadge(p: number) {
  switch (p) {
    case 1: return 'badge-danger'
    case 2: return 'badge-warn'
    default: return ''
  }
}
function priorityText(p: number) {
  switch (p) {
    case 1: return '最高优先级'
    case 2: return '高优先级'
    case 3: return '中优先级'
    default: return '建议'
  }
}

function annotTypeText(t: string) {
  const map: Record<string, string> = {
    positive: '亮点', negative: '不足', filler: '口头语',
    pause: '停顿', repeat: '重复', structure: '结构', content: '内容',
  }
  return map[t] || t
}

function splitTags(s?: string) {
  if (!s) return []
  return s.split(/[;；,，、\n]/).map((t) => t.trim()).filter(Boolean)
}

function fmtMin(t?: string) {
  if (!t) return ''
  return t.replace('T', ' ').slice(0, 16)
}
function fmtMs(ms?: number) {
  const v = Math.max(0, Math.floor(ms || 0))
  const total = Math.floor(v / 1000)
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
}
function markPos(startMs: number, durMs: number) {
  if (!durMs) return 0
  return Math.min(100, Math.max(0, (startMs / durMs) * 100))
}

function refOf(q: QuestionReview): AnswerReference | undefined {
  return (report.value?.references || []).find((ref) => ref.question_content === q.question_content)
}
function isRefLocked(ref: AnswerReference) {
  return ref.is_vip_only && !userStore.isVip
}

/* ---------- 音频播放 ---------- */
let audio: HTMLAudioElement | null = null
function togglePlay(q: QuestionReview, ev: MouseEvent) {
  const btn = ev.currentTarget as HTMLButtonElement
  if (audio) {
    audio.pause()
    audio = null
    btn.textContent = '▶'
    return
  }
  if (!q.answer_audio_url) {
    toast('音频已不可用')
    return
  }
  audio = new Audio(q.answer_audio_url)
  audio.onended = () => {
    btn.textContent = '▶'
    audio = null
  }
  audio.play().catch(() => toast('音频播放失败'))
  btn.textContent = '❚❚'
}

/* ---------- 数据加载与操作 ---------- */
async function loadReport() {
  loading.value = true
  try {
    if (isShareMode.value) {
      const token = route.params.token as string
      report.value = await getSharedReport(token) as unknown as Report
    } else {
      const id = Number(route.params.id)
      report.value = await getReport(id) as unknown as Report
    }
  } catch {
    report.value = null
    if (!isShareMode.value) toast('报告加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

async function onRetry() {
  if (!report.value) return
  retrying.value = true
  try {
    await retryReport(report.value.id)
    toast('已重新生成，请稍后刷新查看')
    await loadReport()
  } catch {
    // 错误已由请求拦截器统一提示
  } finally {
    retrying.value = false
  }
}

async function onShare() {
  if (!report.value) return
  sharing.value = true
  try {
    const r = await shareReport(report.value.id) as unknown as
      { share_url?: string; url?: string; token?: string }
    const url =
      r.share_url || r.url ||
      (r.token ? `${window.location.origin}/share/${r.token}` : '')
    if (url) {
      shareUrl.value = url
      shareModalOpen.value = true
    } else {
      toast('未能生成分享链接')
    }
  } catch {
    // 错误已由请求拦截器统一提示
  } finally {
    sharing.value = false
  }
}

function copyShare() {
  if (!shareUrl.value) return
  navigator.clipboard?.writeText(shareUrl.value)
    .then(() => toast('分享链接已复制'))
    .catch(() => toast('复制失败，请手动选择链接复制'))
}

async function onExport() {
  if (!report.value) return
  exporting.value = true
  try {
    await exportReport(report.value.id)
    toast('已加入导出队列，完成后可下载 PDF')
  } catch {
    // 错误已由请求拦截器统一提示
  } finally {
    exporting.value = false
  }
}

onMounted(loadReport)
</script>

<style scoped>
/* 分享页为独立路由（无 .page 容器），补一层页面边距 */
.share-page {
  min-height: 100vh;
  padding: 20px;
}
</style>
