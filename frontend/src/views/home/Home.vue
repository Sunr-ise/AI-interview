<template>
  <div class="page-inner">
    <!-- 问候 Hero -->
    <div class="hero">
      <div class="hero-main">
        <h2>{{ greeting }}，{{ nickname }}。今天也要练一场吗？</h2>
        <p>{{ heroDesc }}</p>
        <div class="hero-meta">
          <div><div class="hm-v">{{ stats.total_sessions ?? '—' }}</div><div class="hm-l">累计面试场次</div></div>
          <div><div class="hm-v">{{ stats.latest_score ?? '—' }}</div><div class="hm-l">最近一次得分</div></div>
          <div><div class="hm-v">{{ stats.improvement != null ? (stats.improvement > 0 ? '+' : '') + stats.improvement : '—' }}</div><div class="hm-l">较首场提升</div></div>
          <div><div class="hm-v">{{ durationText }}</div><div class="hm-l">累计练习时长</div></div>
        </div>
      </div>
      <button class="btn btn-lg" @click="$router.push('/setup')">开始模拟面试</button>
    </div>

    <!-- 快捷入口 -->
    <div class="quick-grid mt16">
      <button class="quick-card" @click="$router.push('/resume')">
        <div class="qc-ic" style="background:var(--brand-50);color:var(--brand-600)">▤</div>
        <b>上传 / 更新简历</b><span>解析后用于生成追问</span>
      </button>
      <button class="quick-card" @click="$router.push('/setup')">
        <div class="qc-ic" style="background:var(--purple-50);color:var(--purple-600)">◎</div>
        <b>配置面试官</b><span>人设 · 难度 · 音色</span>
      </button>
      <button class="quick-card" @click="$router.push('/growth')">
        <div class="qc-ic" style="background:var(--ok-50);color:var(--ok-600)">◔</div>
        <b>查看成长曲线</b><span>六维能力变化趋势</span>
      </button>
      <button class="quick-card" @click="$router.push('/content')">
        <div class="qc-ic" style="background:var(--warn-50);color:var(--warn-600)">▣</div>
        <b>题库与面经</b><span>按薄弱维度推荐</span>
      </button>
    </div>

    <div class="grid g-side mt16">
      <!-- 最近报告 -->
      <div class="card">
        <div class="card-head">
          <h3>最近面试报告</h3>
          <span class="sub" v-if="reports.length">共 {{ total }} 场</span>
          <div class="right"><button class="btn btn-sm btn-ghost" @click="$router.push('/report')">查看全部</button></div>
        </div>
        <div class="card-body" style="padding-top:6px">
          <div v-if="loading" class="empty"><div class="ic">◌</div><p>加载中…</p></div>
          <div v-else-if="!reports.length" class="empty">
            <div class="ic">▦</div>
            <p>还没有面试记录</p>
            <button class="btn btn-primary btn-sm mt12" @click="$router.push('/setup')">发起第一场面试</button>
          </div>
          <div class="list-item" v-for="r in reports" :key="r.id">
            <div style="width:44px;text-align:center">
              <div style="font-size:19px;font-weight:700" class="mono">{{ r.total_score ?? '—' }}</div>
              <div class="t-xs dim">{{ r.grade || '' }}</div>
            </div>
            <div class="li-main">
              <div class="li-title">{{ r.summary || ('报告 #' + r.report_no) }}</div>
              <div class="li-sub">{{ formatTime(r.generated_at || r.created_at) }} · {{ statusText(r.status) }}</div>
            </div>
            <button class="btn btn-sm btn-outline-brand" @click="$router.push(`/report/${r.id}`)">查看报告</button>
          </div>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:16px">
        <!-- 能力雷达 -->
        <div class="card">
          <div class="card-head"><h3>能力雷达</h3><span class="sub">最近一场</span></div>
          <div class="card-body" style="padding:8px 12px 12px">
            <svg v-if="radar.axes.length" class="chart" viewBox="0 0 300 250">
              <!-- 网格 -->
              <polygon v-for="g in [0.25, 0.5, 0.75, 1]" :key="g"
                :points="ringPoints(g)" fill="none" stroke="var(--line)" stroke-width="1" />
              <!-- 轴线 -->
              <line v-for="(a, i) in radar.axes" :key="'l' + i"
                :x1="radar.cx" :y1="radar.cy" :x2="axisPoint(i, 1).x" :y2="axisPoint(i, 1).y"
                stroke="var(--line-soft)" stroke-width="1" />
              <!-- 数据面 -->
              <polygon :points="dataPoints()" fill="var(--brand-fill)" stroke="var(--brand-600)" stroke-width="1.5" />
              <circle v-for="(p, i) in dataPointsArray()" :key="'p' + i"
                :cx="p.x" :cy="p.y" r="2.5" fill="var(--brand-600)" />
              <!-- 标签 -->
              <text v-for="(a, i) in radar.axes" :key="'t' + i"
                :x="labelPoint(i).x" :y="labelPoint(i).y" text-anchor="middle" dominant-baseline="middle"
                font-size="11" fill="var(--ink-500)">{{ a.name }}</text>
            </svg>
            <div v-else class="empty" style="padding:32px 16px"><p>完成一场面试后生成雷达图</p></div>
          </div>
        </div>

        <!-- 薄弱维度 -->
        <div class="card">
          <div class="card-head"><h3>薄弱维度</h3>
          <span class="badge badge-warn" v-if="weakDims.length">需重点突破</span></div>
          <div class="card-body" style="padding-top:8px">
            <div v-if="!weakDims.length" class="empty" style="padding:28px 16px"><p>暂无评估数据</p></div>
            <div class="weak-item" v-for="d in weakDims" :key="d.code">
              <div style="flex:1">
                <div class="row-between">
                  <span class="t-sm strong">{{ d.name }}</span>
                  <span class="t-sm mono strong" :style="{ color: d.score < 60 ? 'var(--warn-600)' : 'var(--ink-700)' }">{{ d.score }}</span>
                </div>
                <div class="bar mt8" :class="d.score < 60 ? 'danger' : 'warn'"><i :style="{ width: d.score + '%' }"></i></div>
              </div>
            </div>
            <button v-if="weakDims.length" class="btn btn-sm btn-block mt12" @click="$router.push('/content')">针对性练习推荐</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useUserStore } from '@/stores/user'
import { listReports, type ReportListItem } from '@/api/report'
import { getStats, listSnapshots, type GrowthStat, type Snapshot } from '@/api/growth'

const userStore = useUserStore()
const nickname = computed(() => userStore.user?.nickname || '同学')

const stats = ref<GrowthStat>({} as GrowthStat)
const reports = ref<ReportListItem[]>([])
const total = ref(0)
const snapshots = ref<Snapshot[]>([])
const loading = ref(true)

const DIM_NAME_MAP: Record<string, string> = {
  professional_depth: '专业深度',
  experience_evidence: '经历真实性',
  logic_clarity: '逻辑结构',
  speech_delivery: '沟通表达',
  resilience: '应变抗压',
  professionalism: '职业素养',
}

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const heroDesc = computed(() => {
  const n = stats.value.total_sessions
  const s = stats.value.latest_score
  if (!n) return '上传简历、选定目标岗位，开始你的第一场 AI 模拟面试。'
  return `你已练习 ${n} 场，最近一次${s != null ? ` ${s} 分` : ''}。继续保持，薄弱维度已为你标出。`
})

const durationText = computed(() => {
  const ms = stats.value.total_duration_ms
  if (!ms) return '—'
  const min = Math.round(ms / 60000)
  if (min < 60) return `${min}m`
  return `${Math.floor(min / 60)}h ${min % 60}m`
})

const latestSnapshot = computed<Snapshot | null>(() => snapshots.value[0] || null)

const radar = computed(() => {
  const snap = latestSnapshot.value
  const entries = snap && snap.dimension_json ? Object.entries(snap.dimension_json).slice(0, 6) : []
  return {
    cx: 150,
    cy: 122,
    radius: 78,
    axes: entries.map(([code, score]) => ({
      code,
      name: DIM_NAME_MAP[code] || code,
      score: Number(score) || 0,
    })),
  }
})

const weakDims = computed(() => {
  return [...radar.value.axes]
    .sort((a, b) => a.score - b.score)
    .slice(0, 2)
    .map((a) => ({ code: a.code, name: a.name, score: a.score }))
})

function axisPoint(i: number, ratio: number) {
  const n = radar.value.axes.length
  const angle = (Math.PI * 2 * i) / n - Math.PI / 2
  return {
    x: radar.value.cx + radar.value.radius * ratio * Math.cos(angle),
    y: radar.value.cy + radar.value.radius * ratio * Math.sin(angle),
  }
}
function ringPoints(ratio: number) {
  return radar.value.axes.map((_, i) => {
    const p = axisPoint(i, ratio)
    return `${p.x},${p.y}`
  }).join(' ')
}
function dataPointsArray() {
  return radar.value.axes.map((a, i) => axisPoint(i, Math.max(0.06, a.score / 100)))
}
function dataPoints() {
  return dataPointsArray().map((p) => `${p.x},${p.y}`).join(' ')
}
function labelPoint(i: number) {
  const p = axisPoint(i, 1.22)
  return { x: Math.max(24, Math.min(276, p.x)), y: p.y }
}

function formatTime(t?: string) {
  if (!t) return ''
  return t.replace('T', ' ').slice(0, 16)
}
function statusText(s: number) {
  return ['生成中', '已完成', '失败重试中'][s] || '已完成'
}

onMounted(async () => {
  try {
    const [s, r, snaps] = await Promise.allSettled([
      getStats(),
      listReports(1, 4),
      listSnapshots(5),
    ])
    if (s.status === 'fulfilled') stats.value = s.value as any
    if (r.status === 'fulfilled') {
      const rv: any = r.value
      reports.value = rv.list || []
      total.value = rv.total || 0
    }
    if (snaps.status === 'fulfilled') snapshots.value = (snaps.value as any) || []
  } finally {
    loading.value = false
  }
})
</script>
