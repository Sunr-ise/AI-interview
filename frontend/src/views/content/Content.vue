<template>
  <div class="page-inner">
    <!-- 薄弱维度推荐 -->
    <div class="notice mb16">
      <span class="ic">◈</span>
      <div v-if="weakDims.length">
        <b>根据你的薄弱维度推荐</b>：{{ weakText }}，已为你优先推荐相关题库与面试技巧内容。
      </div>
      <div v-else>
        <b>内容中心</b>：完成首场模拟面试后，这里会根据你的薄弱维度智能推荐题库、面经与面试技巧。
      </div>
    </div>

    <div class="card">
      <div style="padding:0 18px">
        <div class="tabs">
          <div class="tab" :class="{ active: activeTab === 'bank' }" @click="activeTab = 'bank'">岗位题库</div>
          <div class="tab" :class="{ active: activeTab === 'exp' }" @click="activeTab = 'exp'">面经</div>
          <div class="tab" :class="{ active: activeTab === 'skill' }" @click="activeTab = 'skill'">面试技巧</div>
        </div>
      </div>

      <!-- ---------- 岗位题库 ---------- -->
      <div v-show="activeTab === 'bank'" class="card-body">
        <div class="row wrap mb16" style="gap:10px">
          <select v-model="qFilters.stage" class="input" style="width:130px;height:32px" @change="reloadQuestions">
            <option value="">全部阶段</option>
            <option value="P1">开场</option>
            <option value="P2">简历深挖</option>
            <option value="P3">专业能力</option>
            <option value="P4">行为面试</option>
            <option value="P5">反向提问</option>
          </select>
          <select v-model="qFilters.difficulty" class="input" style="width:120px;height:32px" @change="reloadQuestions">
            <option value="">全部难度</option>
            <option value="junior">初级</option>
            <option value="mid">中级</option>
            <option value="senior">高级</option>
          </select>
          <div style="flex:1"></div>
          <input
            v-model="qFilters.keyword"
            class="input"
            style="width:220px;height:32px"
            placeholder="搜索岗位 / 题目关键词"
            @keyup.enter="reloadQuestions"
          />
          <button class="btn btn-sm btn-primary" style="height:32px" @click="reloadQuestions">搜索</button>
        </div>

        <table class="table">
          <thead>
            <tr><th>题目</th><th style="width:110px">阶段</th><th style="width:90px">难度</th><th style="width:90px">出现频次</th><th style="width:160px">关联考点</th><th style="width:110px"></th></tr>
          </thead>
          <tbody>
            <tr v-for="q in questions" :key="q.id">
              <td>
                <div class="t-sm strong" style="line-height:1.6">{{ q.content }}</div>
                <div v-if="q.answer_hint" class="t-xs muted mt8">{{ q.answer_hint }}</div>
              </td>
              <td><span class="chip">{{ stageMap[q.stage] || q.stage }}</span></td>
              <td><span class="badge" :class="diffBadge[q.difficulty] || ''">{{ difficultyMap[q.difficulty] || q.difficulty }}</span></td>
              <td class="mono">{{ hotLabel(q.hot_score) }}</td>
              <td class="t-xs muted">{{ q.exam_point || q.tags || '—' }}</td>
              <td><button class="btn btn-sm" @click="toast('已加入练习，去「发起面试」开始吧')">加入练习</button></td>
            </tr>
          </tbody>
        </table>

        <div v-if="loading.q" class="empty"><p>加载中…</p></div>
        <div v-else-if="!questions.length" class="empty">
          <div class="ic">▣</div>
          <p>暂无符合条件的题目，换个筛选试试</p>
        </div>

        <div v-if="!loading.q && questions.length" class="row-between mt16">
          <span class="t-xs muted">共 {{ qPage.total }} 题 · 第 {{ qPage.page }} / {{ totalPages }} 页</span>
          <div class="row">
            <button class="btn btn-sm" :disabled="qPage.page <= 1" @click="goQuestionPage(qPage.page - 1)">上一页</button>
            <button class="btn btn-sm" :disabled="qPage.page >= totalPages" @click="goQuestionPage(qPage.page + 1)">下一页</button>
          </div>
        </div>
      </div>

      <!-- ---------- 面经 ---------- -->
      <div v-show="activeTab === 'exp'" class="card-body">
        <div class="row mb16">
          <input
            v-model="pFilters.keyword"
            class="input"
            style="width:260px;height:32px"
            placeholder="搜索面经关键词"
            @keyup.enter="loadPosts"
          />
          <button class="btn btn-sm btn-primary" style="height:32px" @click="loadPosts">搜索</button>
        </div>

        <div v-if="loading.p" class="empty"><p>加载中…</p></div>
        <div v-else class="grid g3">
          <div v-for="p in postList" :key="p.id" class="card" style="margin:0;cursor:pointer" @click="viewPost(p)">
            <div class="card-body">
              <span v-if="p.company_name" class="badge badge-brand">{{ p.company_name }}</span>
              <span v-else-if="p.industry" class="badge">{{ p.industry }}</span>
              <div class="t-sm strong mt8" style="line-height:1.6">{{ p.title }}</div>
              <div class="t-xs muted mt8" style="line-height:1.7">{{ p.summary || '点击查看完整面经' }}</div>
              <div class="t-xs dim mt12">
                {{ fmtViews(p.view_count) }}阅读 · {{ p.like_count || 0 }} 赞<template v-if="p.published_at"> · {{ formatDate(p.published_at) }}</template>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- ---------- 面试技巧 ---------- -->
      <div v-show="activeTab === 'skill'" class="card-body">
        <div class="grid g2">
          <div class="card" style="margin:0">
            <div class="card-head"><h3>STAR 法则：让经历有说服力</h3><span class="badge badge-ok">推荐</span></div>
            <div class="card-body">
              <div class="parse-block">
                <div class="pb-head"><span class="pb-title">S 情境</span></div>
                <div class="pb-body">用一句话交代背景，不要超过 15 秒。</div>
              </div>
              <div class="parse-block">
                <div class="pb-head"><span class="pb-title">T 任务</span></div>
                <div class="pb-body">明确你要解决的具体问题，以及为什么是你。</div>
              </div>
              <div class="parse-block">
                <div class="pb-head"><span class="pb-title">A 行动</span></div>
                <div class="pb-body">讲你个人做了什么，避免「我们」三个字带过一切。</div>
              </div>
              <div class="parse-block">
                <div class="pb-head"><span class="pb-title">R 结果</span></div>
                <div class="pb-body">必须有数字。没有数字的经历，在面试官眼里约等于没做过。</div>
              </div>
            </div>
          </div>

          <div style="display:flex;flex-direction:column;gap:16px">
            <div class="card" style="margin:0">
              <div class="card-head"><h3>常见题型拆解</h3></div>
              <div class="card-body" style="padding-top:6px">
                <div v-for="(a, i) in skillList" :key="a.id || i" class="list-item" style="cursor:pointer" @click="viewArticle(a)">
                  <div class="li-main">
                    <div class="li-title">{{ a.title }}</div>
                    <div class="li-sub">{{ a.summary || categoryMap[a.category] || '面试技巧' }}</div>
                  </div>
                  <span class="t-xs dim">{{ a.read_minutes || 8 }} min</span>
                </div>
              </div>
            </div>

            <div class="card" style="margin:0">
              <div class="card-head"><h3>避坑指南</h3></div>
              <div class="card-body" style="padding-top:6px">
                <div class="diag-item">
                  <div class="diag-ic bad">×</div>
                  <div>
                    <div class="t-sm strong">说「我们做了…」却讲不清自己做了什么</div>
                    <div class="t-sm muted">追问一来就露馅。把「我们」换成「我负责…」。</div>
                  </div>
                </div>
                <div class="diag-item">
                  <div class="diag-ic bad">×</div>
                  <div>
                    <div class="t-sm strong">用概念回答概念</div>
                    <div class="t-sm muted">被问虚拟 DOM 就背定义，不如讲一次具体调优经历。</div>
                  </div>
                </div>
                <div class="diag-item">
                  <div class="diag-ic warn">!</div>
                  <div>
                    <div class="t-sm strong">把失败经历说得像成功经历</div>
                    <div class="t-sm muted">面试官要的是复盘能力，不是完美履历。</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 内容详情弹窗 -->
    <div v-if="detailVisible" class="modal-mask show" @click.self="detailVisible = false">
      <div class="modal">
        <div class="modal-head">
          <h3>{{ detail?.title }}</h3>
        </div>
        <div class="modal-body">
          <div v-if="detail?.company_name" class="mb12">
            <span class="badge badge-brand">{{ detail.company_name }}</span>
            <span v-if="detail.job_title" class="chip" style="margin-left:6px">{{ detail.job_title }}</span>
          </div>
          <div v-if="detail?.summary" class="t-sm muted mb12">{{ detail.summary }}</div>
          <div style="white-space:pre-wrap;line-height:1.8">{{ detail?.content || '暂无正文内容' }}</div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="detailVisible = false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { listQuestions, listPosts, listArticles } from '@/api/content'
import { listSnapshots } from '@/api/growth'
import { toast } from '@/utils/ui'
import dayjs from 'dayjs'

const activeTab = ref('bank')
const detailVisible = ref(false)
const detail = ref<any>(null)

const questions = ref<any[]>([])
const posts = ref<any[]>([])
const articles = ref<any[]>([])
const loading = reactive({ q: false, p: false, a: false })
const qPage = reactive({ page: 1, page_size: 10, total: 0 })

const qFilters = reactive({ keyword: '', stage: '', difficulty: '' })
const pFilters = reactive({ keyword: '' })

const weakDims = ref<{ name: string; score: number }[]>([])

const stageMap: Record<string, string> = {
  P1: '开场', P2: '简历深挖', P3: '专业能力', P4: '行为面试', P5: '反向提问',
}
const difficultyMap: Record<string, string> = {
  junior: '初级', mid: '中级', senior: '高级',
}
const diffBadge: Record<string, string> = {
  junior: '', mid: 'badge-warn', senior: 'badge-danger',
}
const categoryMap: Record<string, string> = {
  basic: '基础知识', skill: '表达技能', behavior: '行为面试', case: '实战案例',
}
const dimensionMap: Record<string, string> = {
  professional_depth: '专业深度', experience_evidence: '经历真实性',
  logic_clarity: '逻辑清晰', speech_delivery: '沟通表达',
  resilience: '应变抗压', professionalism: '职业素养',
}

// 接口无数据时的原型示例面经，保证页面结构完整
const samplePosts = [
  {
    id: -1, title: '字节前端三面复盘：被追问到怀疑人生', company_name: '字节跳动',
    summary: '三面全程围绕一个项目深挖，从技术选型追到数据指标，再到失败复盘。经验是：每个数字都要经得起三层追问。',
    content: '三面全程围绕一个项目深挖，从技术选型追到数据指标，再到失败复盘。\n\n经验总结：\n1. 每个数字都要经得起三层追问；\n2. 技术选型要能讲清 trade-off；\n3. 失败复盘比成功经历更能体现思考深度。',
    view_count: 23000, like_count: 486, published_at: '2026-08-20',
  },
  {
    id: -2, title: '腾讯前端一面：算法 + 工程化各占一半', company_name: '腾讯',
    summary: '手写了防抖节流和 Promise.all，随后聊了 CI/CD 与灰度发布。重点准备工程化体系的完整链路。',
    content: '一面手写了防抖节流和 Promise.all，随后聊了 CI/CD 与灰度发布。\n\n建议重点准备工程化体系的完整链路：构建、部署、监控、回滚。',
    view_count: 18000, like_count: 352, published_at: '2026-08-14',
  },
  {
    id: -3, title: '阿里前端：行为面占了整整 25 分钟', company_name: '阿里巴巴',
    summary: '几乎没问技术细节，全程追问「为什么」。建议提前准备 5 个 STAR 案例并反复打磨。',
    content: '几乎没问技术细节，全程追问「为什么」。\n\n建议提前准备 5 个 STAR 案例并反复打磨，每个案例都要有可量化的结果。',
    view_count: 11000, like_count: 268, published_at: '2026-08-09',
  },
]

const sampleSkills = [
  { id: -1, title: '自我介绍：60 秒版本怎么讲', summary: '一个标签 + 两个数字 + 一个动机', category: 'basic', read_minutes: 8, content: '60 秒自我介绍公式：一个身份标签 + 两个量化成果 + 一个求职动机。\n\n示例：「我是有 3 年前端经验的工程师，主导过日活 50 万的列表页性能优化，希望加入贵团队深耕工程化。」' },
  { id: -2, title: '项目深挖：如何应对三层追问', summary: '预判追问点，提前准备数据', category: 'case', read_minutes: 12, content: '面试官的三层追问：\n1. 你做了什么？\n2. 为什么这么做？\n3. 数据证明效果如何？\n\n提前为每个项目准备这三层答案。' },
  { id: -3, title: '反向提问：问什么显得有思考', summary: '避开薪资与加班，问挑战与标准', category: 'behavior', read_minutes: 6, content: '推荐问题：\n1. 这个岗位未来半年最大的挑战是什么？\n2. 团队如何衡量新人的前三个月表现？\n3. 目前团队在技术上最想解决的问题是什么？' },
]

const totalPages = computed(() => Math.max(1, Math.ceil(qPage.total / qPage.page_size)))

const postList = computed(() => posts.value.length ? posts.value : samplePosts)
const skillList = computed(() => articles.value.length ? articles.value : sampleSkills)

const weakText = computed(() =>
  weakDims.value.map(d => `${d.name}（${d.score}）`).join('与') + ' 连续偏低'
)

async function loadQuestions() {
  loading.q = true
  try {
    const r: any = await listQuestions({
      job_title: qFilters.keyword || undefined,
      stage: qFilters.stage || undefined,
      difficulty: qFilters.difficulty || undefined,
      page: qPage.page, page_size: qPage.page_size,
    })
    questions.value = r.list || []
    qPage.total = r.total || 0
  } catch {
    questions.value = []
    qPage.total = 0
  } finally {
    loading.q = false
  }
}

function reloadQuestions() {
  qPage.page = 1
  loadQuestions()
}

function goQuestionPage(p: number) {
  qPage.page = p
  loadQuestions()
}

async function loadPosts() {
  loading.p = true
  try {
    const r: any = await listPosts({
      keyword: pFilters.keyword || undefined,
      page: 1, page_size: 9,
    })
    posts.value = r.list || []
  } catch {
    posts.value = []
  } finally {
    loading.p = false
  }
}

async function loadArticles() {
  loading.a = true
  try {
    const r: any = await listArticles({ page: 1, page_size: 6 })
    articles.value = r.list || []
  } catch {
    articles.value = []
  } finally {
    loading.a = false
  }
}

async function loadWeakDims() {
  try {
    const list = await listSnapshots(1)
    const latest = Array.isArray(list) ? list[0] : null
    const dims = latest?.dimension_json
    if (!dims) return
    weakDims.value = Object.entries(dims)
      .map(([code, score]) => ({ name: dimensionMap[code] || code, score: score as number }))
      .sort((a, b) => a.score - b.score)
      .slice(0, 2)
  } catch {
    // 未登录或无数据时保持默认推荐文案
  }
}

function viewPost(item: any) {
  detail.value = item
  detailVisible.value = true
}

function viewArticle(item: any) {
  detail.value = item
  detailVisible.value = true
}

function hotLabel(score?: number) {
  if (score == null) return '—'
  if (score >= 80) return '高'
  if (score >= 50) return '中'
  return '低'
}

function fmtViews(n?: number) {
  if (!n) return '0 '
  if (n >= 10000) return `${(n / 10000).toFixed(1)} 万`
  return `${n} `
}

function formatDate(d: string) {
  return dayjs(d).format('YYYY-MM-DD')
}

onMounted(() => {
  loadQuestions()
  loadPosts()
  loadArticles()
  loadWeakDims()
})
</script>
