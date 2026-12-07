<template>
  <div class="page-inner wide">
    <!-- 顶部统计 -->
    <div class="grid g4">
      <div class="card stat">
        <div class="label">累计场次</div>
        <div class="value">{{ stats.total_sessions || 0 }}<small> 场</small></div>
        <div class="delta muted">完成面试后自动记录</div>
      </div>
      <div class="card stat">
        <div class="label">平均得分</div>
        <div class="value">{{ stats.avg_score != null ? Number(stats.avg_score).toFixed(1) : '—' }}</div>
        <div
          v-if="stats.improvement != null"
          class="delta"
          :class="(stats.improvement ?? 0) >= 0 ? 'up' : 'down'"
        >
          较首场 {{ (stats.improvement ?? 0) >= 0 ? '+' : '' }}{{ stats.improvement }}
        </div>
        <div v-else class="delta muted">完成 2 场后可见变化</div>
      </div>
      <div class="card stat">
        <div class="label">累计时长</div>
        <div class="value">{{ durationText }}</div>
        <div class="delta muted">平均 {{ avgMinutes }} 分钟/场</div>
      </div>
      <div class="card stat">
        <div class="label">提升最快维度</div>
        <div class="value" style="font-size:19px;padding-top:5px">{{ topDim ? topDim.name : '—' }}</div>
        <div v-if="topDim" class="delta up">
          {{ topDim.first }} → {{ topDim.last }}（{{ topDim.diff >= 0 ? '+' : '' }}{{ topDim.diff }}）
        </div>
        <div v-else class="delta muted">完成 2 场后可见</div>
      </div>
    </div>

    <!-- 能力雷达图 -->
    <div class="card mt16">
      <div class="card-head">
        <h3>能力雷达图</h3>
        <div class="right">
          <label class="radar-cb" :class="{ disabled: chrono.length < 2 }">
            <input type="checkbox" v-model="showCompare" :disabled="chrono.length < 2" />
            对比首场
          </label>
        </div>
      </div>
      <div class="card-body radar-layout">
        <svg v-if="radarData.length" class="radar-chart" viewBox="0 0 400 400">
          <!-- 网格六边形 -->
          <polygon
            v-for="v in [25, 50, 75, 100]" :key="'grid' + v"
            :points="radarHexPts(v)"
            fill="none" stroke="var(--line-soft)" stroke-width="1"
          />
          <!-- 网格刻度 -->
          <text
            v-for="v in [50, 100]" :key="'gv' + v"
            :x="RC + 4" :y="radarPt(-90, v).y + 4" font-size="10" fill="var(--ink-400)"
          >{{ v }}</text>
          <!-- 轴线 -->
          <line
            v-for="(a, i) in RAXES" :key="'ax' + i"
            :x1="RC" :y1="RC"
            :x2="radarPt(a, 100).x" :y2="radarPt(a, 100).y"
            stroke="var(--line-soft)" stroke-width="1"
          />
          <!-- 首场对比多边形 -->
          <polygon
            v-if="showCompare && firstPolygon"
            :points="firstPolygon"
            fill="rgba(180,180,180,.1)" stroke="var(--ink-300)"
            stroke-width="1.5" stroke-dasharray="5 4"
          />
          <!-- 最新多边形 -->
          <polygon
            :points="latestPolygon"
            fill="rgba(79,70,229,.12)" stroke="var(--primary-color, #4f46e5)"
            stroke-width="2"
          />
          <!-- 顶点圆点 -->
          <circle
            v-for="(p, i) in latestVertices" :key="'rv' + i"
            :cx="p.x" :cy="p.y" r="4"
            fill="var(--primary-color, #4f46e5)" stroke="#fff" stroke-width="2"
          />
          <!-- 分数标签 -->
          <text
            v-for="(d, i) in radarData" :key="'rl' + i"
            :x="radarPt(RAXES[i], d.value).x"
            :y="radarPt(RAXES[i], d.value).y - 8"
            text-anchor="middle" font-size="11"
            fill="var(--primary-color, #4f46e5)" font-weight="600"
          >{{ d.value }}</text>
          <!-- 维度名称 -->
          <text
            v-for="(d, i) in radarData" :key="'dn' + i"
            :x="radarPt(RAXES[i], 122).x"
            :y="radarPt(RAXES[i], 122).y + 4"
            text-anchor="middle" font-size="12" fill="var(--ink-500)"
          >{{ d.name }}</text>
        </svg>
        <div v-else-if="!loading" class="empty" style="padding: 40px 20px">
          <div class="ic">⬡</div>
          <p>完成面试后，这里会展示能力雷达图</p>
        </div>

        <!-- 右侧图例 -->
        <div v-if="radarData.length" class="radar-side">
          <div class="t-sm strong mb12">最新能力评估</div>
          <div v-for="(d, i) in radarData" :key="d.code" class="radar-legend">
            <span class="radar-dot" :style="{ background: d.color }"></span>
            <span class="radar-name">{{ d.name }}</span>
            <span class="radar-val mono">{{ d.value }}</span>
            <span
              v-if="showCompare && firstRadarData[i]"
              class="radar-diff"
              :class="{ up: d.value - firstRadarData[i].value >= 0, down: d.value - firstRadarData[i].value < 0 }"
            >{{ d.value - firstRadarData[i].value >= 0 ? '+' : '' }}{{ d.value - firstRadarData[i].value }}</span>
          </div>
          <div class="radar-meta mt12">
            <div v-if="showCompare" class="t-xs dim">
              <span class="radar-line dash"></span>
              首场 {{ fmtMD(chrono[0]?.snapshot_date) }}
            </div>
            <div class="t-xs dim">
              <span class="radar-line solid"></span>
              最新 {{ fmtMD(chrono[chrono.length - 1]?.snapshot_date) }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 六维能力趋势 -->
    <div class="card mt16">
      <div class="card-head">
        <h3>六维能力趋势</h3>
        <div class="right">
          <div class="seg">
            <button :class="{ active: range === 8 }" @click="setRange(8)">近 8 场</button>
            <button :class="{ active: range === 5 }" @click="setRange(5)">近 5 场</button>
          </div>
        </div>
      </div>
      <div class="card-body">
        <div v-if="dims.length" class="legend mb12">
          <div
            v-for="d in dims" :key="d.code"
            class="legend-item" :class="{ off: dimOn[d.code] === false }"
            @click="toggleDim(d.code)"
          >
            <i :style="{ background: d.color }"></i>{{ d.name }}
          </div>
        </div>

        <svg v-if="chartSnaps.length" class="chart" viewBox="0 0 900 320">
          <!-- 网格与 Y 轴刻度 -->
          <g v-for="v in GRID_VALUES" :key="'g' + v">
            <line :x1="L" :y1="yScale(v)" :x2="W - R" :y2="yScale(v)" stroke="var(--line-soft)" stroke-width="1" />
            <text :x="L - 10" :y="yScale(v) + 4" text-anchor="end" font-size="11" fill="var(--ink-400)">{{ v }}</text>
          </g>
          <!-- 基准线 70 -->
          <line :x1="L" :y1="yScale(70)" :x2="W - R" :y2="yScale(70)" stroke="var(--ink-300)" stroke-width="1" stroke-dasharray="5 4" />
          <text :x="W - R" :y="yScale(70) - 6" text-anchor="end" font-size="10.5" fill="var(--ink-400)">基准线 70</text>
          <!-- X 轴标签 -->
          <text
            v-for="(s, i) in chartSnaps" :key="'x' + i"
            :x="xPos(i)" y="306" text-anchor="middle" font-size="11" fill="var(--ink-400)"
          >{{ fmtMD(s.snapshot_date) }}</text>
          <!-- 免费版更早场次遮罩 -->
          <template v-if="!userStore.isVip && chartSnaps.length > 5">
            <rect
              :x="L" :y="T"
              :width="xPos(chartSnaps.length - 5) - L"
              :height="H - T - B"
              fill="var(--mask-soft)"
            />
            <line
              :x1="xPos(chartSnaps.length - 5)" :y1="T"
              :x2="xPos(chartSnaps.length - 5)" :y2="H - B"
              stroke="var(--ink-300)" stroke-dasharray="4 3"
            />
            <text :x="xPos(chartSnaps.length - 5) + 8" :y="T + 14" font-size="10.5" fill="var(--ink-400)">
              ← 更早场次为会员可见
            </text>
          </template>
          <!-- 各维度折线 -->
          <g v-for="d in visibleDims" :key="'l' + d.code">
            <polyline
              v-for="(seg, si) in lineSegs(d.code)" :key="si"
              :points="ptsText(seg)" fill="none"
              :stroke="d.color" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"
            />
            <circle
              v-for="(p, pi) in allPts(d.code)" :key="'c' + pi"
              :cx="p.x" :cy="p.y" r="3.2"
              fill="var(--surface-1)" :stroke="d.color" stroke-width="2"
            />
          </g>
        </svg>
        <div v-else-if="!loading" class="empty" style="padding:40px 20px">
          <div class="ic">◔</div>
          <p>完成面试后，这里会展示六维能力趋势</p>
        </div>

        <div v-if="!userStore.isVip" class="notice warn mt16" style="font-size:12.5px">
          <span class="ic">ⓘ</span>
          <div>免费版仅可查看近 5 场趋势点，<a href="javascript:void(0)" @click="$router.push('/membership')">升级会员</a> 可查看全量历史与场次对比。</div>
        </div>
      </div>
    </div>

    <!-- 练习频率 + 历史场次 -->
    <div class="grid g-side-l mt16">
      <div class="card">
        <div class="card-head"><h3>练习频率</h3><span class="sub">近 12 周</span></div>
        <div class="card-body">
          <div class="calendar">
            <span
              v-for="(c, i) in calCells" :key="i"
              class="cal-cell" :class="c.level ? 'l' + c.level : ''"
              :title="c.title"
            ></span>
          </div>
          <div class="row-between mt12">
            <span class="t-xs dim">少</span>
            <div class="row" style="gap:4px">
              <span class="cal-cell" style="width:14px;height:14px"></span>
              <span class="cal-cell l1" style="width:14px;height:14px"></span>
              <span class="cal-cell l2" style="width:14px;height:14px"></span>
              <span class="cal-cell l3" style="width:14px;height:14px"></span>
            </div>
            <span class="t-xs dim">多</span>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>历史场次</h3><span class="sub">共 {{ history.length }} 场</span></div>
        <div style="padding:0">
          <div v-if="loading" class="empty"><div class="ic">◌</div><p>加载中…</p></div>
          <div v-else-if="!history.length" class="empty">
            <div class="ic">▦</div>
            <p>还没有练习记录</p>
            <button class="btn btn-primary btn-sm mt12" @click="$router.push('/setup')">发起第一场面试</button>
          </div>
          <table v-else class="table">
            <thead>
              <tr><th>日期</th><th>目标岗位</th><th>人设</th><th>题量</th><th>时长</th><th>总分</th><th></th></tr>
            </thead>
            <tbody>
              <tr v-for="h in history" :key="h.id">
                <td class="mono">{{ fmtMD(h.started_at) }}</td>
                <td>{{ h.job_title || '—' }}</td>
                <td><span class="chip">{{ personaText(h.persona_code) }}</span></td>
                <td class="mono">{{ h.question_count ?? '—' }}</td>
                <td class="mono">{{ fmtDuration(h.total_duration_ms) }}</td>
                <td>
                  <span v-if="h.total_score != null" class="mono strong">
                    {{ h.total_score }}<span v-if="h.grade" class="t-xs dim" style="font-weight:400"> {{ h.grade }}</span>
                  </span>
                  <span v-else class="dim">—</span>
                </td>
                <td style="text-align:right">
                  <button v-if="h.report_id" class="btn btn-sm btn-ghost" @click="$router.push(`/report/${h.report_id}`)">查看</button>
                  <span v-else class="t-xs dim">未生成</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useUserStore } from '@/stores/user'
import { toast } from '@/utils/ui'
import { listSnapshots, listHistory, getStats } from '@/api/growth'
import type { Snapshot, SessionHistory, GrowthStat } from '@/api/growth'

const userStore = useUserStore()

/* 维度中文名映射（未知 code 直接显示 code） */
const DIM_NAME: Record<string, string> = {
  professional_depth: '专业深度',
  experience_evidence: '经历真实性',
  logic_clarity: '逻辑结构',
  speech_delivery: '沟通表达',
  resilience: '应变抗压',
  professionalism: '职业素养',
}

const PERSONA: Record<string, string> = {
  guide: '温和引导型',
  hr: 'HR 风格型',
  expert: '技术专家型',
  pressure: '压力面试型',
}

const loading = ref(true)
const snapshots = ref<Snapshot[]>([])
const history = ref<SessionHistory[]>([])
const stats = ref<GrowthStat>({ total_sessions: 0, total_duration_ms: 0 } as GrowthStat)

const range = ref(8)
const dimOn = reactive<Record<string, boolean>>({})

interface DimDef { code: string; name: string; color: string }

/* 快照按时间正序（旧 → 新） */
const chrono = computed(() =>
  [...snapshots.value].sort((a, b) => a.snapshot_date.localeCompare(b.snapshot_date)))

const chartSnaps = computed(() => chrono.value.slice(-range.value))

const dims = computed<DimDef[]>(() => {
  const latest = chrono.value[chrono.value.length - 1]
  if (!latest || !latest.dimension_json) return []
  return Object.keys(latest.dimension_json).slice(0, 6).map((code, i) => ({
    code,
    name: DIM_NAME[code] || code,
    color: `var(--chart-${i + 1})`,
  }))
})

const visibleDims = computed(() => dims.value.filter((d) => dimOn[d.code] !== false))

/* 提升最快维度：首场 → 末场分差最大 */
const topDim = computed(() => {
  const snaps = chrono.value
  if (snaps.length < 2) return null
  let best: { name: string; first: number; last: number; diff: number } | null = null
  for (const d of dims.value) {
    const first = snaps[0].dimension_json?.[d.code]
    const last = snaps[snaps.length - 1].dimension_json?.[d.code]
    if (first == null || last == null) continue
    const diff = Number(last) - Number(first)
    if (!best || diff > best.diff) {
      best = { name: d.name, first: Number(first), last: Number(last), diff }
    }
  }
  return best
})

/* ---------- 能力雷达图 ---------- */
const showCompare = ref(false)

const radarData = computed(() => {
  const latest = chrono.value[chrono.value.length - 1]
  if (!latest?.dimension_json) return []
  return dims.value.map((d) => ({
    ...d,
    value: Number(latest.dimension_json[d.code] ?? 0),
  }))
})

const firstRadarData = computed(() => {
  const first = chrono.value[0]
  if (!first?.dimension_json) return []
  return dims.value.map((d) => ({
    code: d.code,
    value: Number(first.dimension_json[d.code] ?? 0),
  }))
})

const RC = 200
const RR = 140
const RAXES = [-90, -30, 30, 90, 150, 210]

function radarPt(angleDeg: number, value: number) {
  const r = (Math.min(100, Math.max(0, value)) / 100) * RR
  const rad = (angleDeg * Math.PI) / 180
  return { x: RC + r * Math.cos(rad), y: RC + r * Math.sin(rad) }
}

function radarHexPts(value: number) {
  return RAXES.map((a) => {
    const p = radarPt(a, value)
    return `${p.x},${p.y}`
  }).join(' ')
}

const latestPolygon = computed(() => {
  if (!radarData.value.length) return ''
  return radarData.value
    .map((d, i) => {
      const p = radarPt(RAXES[i], d.value)
      return `${p.x},${p.y}`
    })
    .join(' ')
})

const firstPolygon = computed(() => {
  if (!firstRadarData.value.length) return ''
  return firstRadarData.value
    .map((d, i) => {
      const p = radarPt(RAXES[i], d.value)
      return `${p.x},${p.y}`
    })
    .join(' ')
})

const latestVertices = computed(() =>
  radarData.value.map((d, i) => radarPt(RAXES[i], d.value))
)

/* ---------- 折线图几何 ---------- */
const W = 900
const H = 320
const L = 46
const R = 18
const T = 16
const B = 40
const GRID_VALUES = [40, 55, 70, 85, 100]

function xPos(i: number) {
  const n = chartSnaps.value.length
  if (n <= 1) return L
  return L + (W - L - R) * (i / (n - 1))
}
function yScale(v: number) {
  const vv = Math.min(100, Math.max(40, v))
  return T + (H - T - B) * (1 - (vv - 40) / 60)
}
function lineSegs(code: string) {
  const segs: { x: number; y: number }[][] = []
  let cur: { x: number; y: number }[] = []
  chartSnaps.value.forEach((s, i) => {
    const v = s.dimension_json?.[code]
    if (v == null) {
      if (cur.length) { segs.push(cur); cur = [] }
    } else {
      cur.push({ x: xPos(i), y: yScale(Number(v)) })
    }
  })
  if (cur.length) segs.push(cur)
  return segs
}
function allPts(code: string) {
  return chartSnaps.value
    .map((s, i) => ({ i, v: s.dimension_json?.[code] }))
    .filter((o) => o.v != null)
    .map((o) => ({ x: xPos(o.i), y: yScale(Number(o.v)) }))
}
function ptsText(seg: { x: number; y: number }[]) {
  return seg.map((p) => `${p.x},${p.y}`).join(' ')
}

/* ---------- 练习频率热力（近 12 周 = 84 天） ---------- */
interface CalCell { level: number; title: string }

function dateKey(d: Date) {
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${m}-${day}`
}

const calCells = computed<CalCell[]>(() => {
  const countMap: Record<string, number> = {}
  history.value.forEach((h) => {
    const d = (h.started_at || '').slice(0, 10)
    if (d) countMap[d] = (countMap[d] || 0) + 1
  })
  const cells: CalCell[] = []
  const today = new Date()
  for (let i = 83; i >= 0; i--) {
    const dt = new Date(today)
    dt.setDate(today.getDate() - i)
    const key = dateKey(dt)
    const count = countMap[key] || 0
    cells.push({
      level: count >= 3 ? 3 : count,
      title: count ? `${key} · ${count} 场练习` : `${key} · 无练习`,
    })
  }
  return cells
})

/* ---------- 统计展示 ---------- */
const durationText = computed(() => {
  const min = Math.round((stats.value.total_duration_ms || 0) / 60000)
  if (!min) return '0m'
  if (min < 60) return `${min}m`
  return `${Math.floor(min / 60)}h ${min % 60}m`
})
const avgMinutes = computed(() => {
  const n = stats.value.total_sessions
  if (!n) return 0
  return Math.round((stats.value.total_duration_ms || 0) / 60000 / n)
})

/* ---------- 工具 ---------- */
function setRange(r: number) {
  range.value = r
}
function toggleDim(code: string) {
  dimOn[code] = dimOn[code] === false
}
function personaText(code?: string) {
  if (!code) return '—'
  return PERSONA[code] || code
}
function fmtMD(iso?: string) {
  if (!iso) return '—'
  return iso.slice(5, 10)
}
function fmtDuration(ms?: number) {
  const v = Math.max(0, Math.floor(ms || 0))
  const total = Math.floor(v / 1000)
  const m = Math.floor(total / 60)
  const s = total % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

onMounted(async () => {
  loading.value = true
  const [s, h, st] = await Promise.allSettled([
    listSnapshots(),
    listHistory(),
    getStats(),
  ])
  if (s.status === 'fulfilled') {
    snapshots.value = (s.value as unknown as Snapshot[]) || []
    dims.value.forEach((d) => { dimOn[d.code] = true })
  } else {
    toast('趋势数据加载失败，请稍后重试')
  }
  if (h.status === 'fulfilled') {
    history.value = (h.value as unknown as SessionHistory[]) || []
  } else {
    toast('历史场次加载失败，请稍后重试')
  }
  if (st.status === 'fulfilled') {
    stats.value = (st.value as unknown as GrowthStat) || stats.value
  }
  loading.value = false
})
</script>

<style scoped>
.radar-layout {
  display: flex;
  gap: 24px;
  align-items: center;
}
.radar-chart {
  width: 360px;
  height: 360px;
  flex-shrink: 0;
}
.radar-side {
  flex: 1;
  min-width: 200px;
}
.radar-legend {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 5px 0;
  font-size: 13px;
}
.radar-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.radar-name {
  flex: 1;
}
.radar-val {
  font-weight: 600;
}
.radar-diff {
  font-size: 12px;
  min-width: 32px;
  text-align: right;
}
.radar-diff.up { color: var(--success-600, #16a34a); }
.radar-diff.down { color: var(--warn-600, #dc2626); }
.radar-meta { line-height: 1.8; }
.radar-line {
  display: inline-block;
  width: 16px;
  height: 2px;
  vertical-align: middle;
  margin-right: 6px;
}
.radar-line.dash {
  border-top: 2px dashed var(--ink-300);
  background: transparent;
}
.radar-line.solid {
  background: var(--primary-color, #4f46e5);
}
.radar-cb {
  font-size: 12px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.radar-cb.disabled {
  opacity: .4;
  cursor: not-allowed;
}
.radar-cb input {
  margin: 0;
}

@media (max-width: 768px) {
  .radar-layout {
    flex-direction: column;
  }
  .radar-chart {
    width: 280px;
    height: 280px;
  }
}
</style>
