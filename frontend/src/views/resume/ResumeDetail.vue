<template>
  <div class="page-inner">
    <!-- ============ 解析结果 ============ -->
    <div class="card">
      <div class="card-head">
        <h3>解析结果</h3>
        <span v-if="detail && !editing" class="badge" :class="statusBadge(detail.parse_status)">
          {{ statusText(detail.parse_status) }}
        </span>
        <div class="right">
          <button class="btn btn-sm" @click="router.back()">← 返回列表</button>
          <template v-if="detail && !editing">
            <button class="btn btn-sm" :disabled="diagnosing" @click="handleDiagnose">
              {{ diagnosing ? '诊断中…' : '简历诊断' }}
            </button>
            <button class="btn btn-sm btn-primary" @click="enterEdit">编辑校正</button>
          </template>
          <template v-else-if="editing">
            <button class="btn btn-sm" @click="cancelEdit">取消</button>
            <button class="btn btn-sm btn-primary" :disabled="saving" @click="save">
              {{ saving ? '保存中…' : '保存' }}
            </button>
          </template>
        </div>
      </div>

      <div class="card-body">
        <div v-if="loading" class="empty">
          <div class="ic">◌</div>
          <p>加载中…</p>
        </div>

        <div v-else-if="!detail" class="empty">
          <div class="ic">▤</div>
          <p>简历加载失败或不存在</p>
          <div class="row" style="justify-content: center; gap: 8px; margin-top: 10px">
            <button class="btn btn-sm" @click="router.back()">返回</button>
            <button class="btn btn-sm btn-primary" @click="loadDetail">重试</button>
          </div>
        </div>

        <!-- ---------- 查看模式 ---------- -->
        <template v-else-if="!editing">
          <div class="row-between mb16">
            <div style="min-width: 0">
              <div style="font-size: 17px; font-weight: 650" class="strong">
                {{ detail.resume_name }}
                <span v-if="detail.is_default" class="badge badge-brand" style="margin-left: 8px">默认</span>
              </div>
              <div class="t-sm muted" style="margin-top: 4px">
                {{ [detail.file_type || '文件', detail.word_count != null ? detail.word_count + ' 字' : '', detail.created_at ? dayjs(detail.created_at).format('YYYY-MM-DD HH:mm') + ' 上传' : '']
                  .filter(Boolean).join(' · ') }}
              </div>
            </div>
            <span v-if="detail.file_url" class="badge">
              <a :href="detail.file_url" target="_blank" style="color: inherit">查看 / 下载原文件</a>
            </span>
          </div>

          <div v-if="!hasAnyContent" class="empty">
            <div class="ic">◔</div>
            <p>暂无可展示的解析内容，可点击右上角「编辑校正」手动补充</p>
          </div>

          <template v-else>
            <div v-for="(edu, i) in detail.education" :key="'edu' + i" class="parse-block">
              <div class="pb-head">
                <span class="pb-title">教育经历 · {{ edu.school_name || '未填写学校' }}</span>
                <span class="pb-sub">{{ [edu.degree, edu.major_name, rangeText(edu.start_date, edu.end_date)].filter(Boolean).join(' · ') }}</span>
              </div>
              <div v-if="edu.gpa || edu.description" class="pb-body">
                <div v-if="edu.gpa">GPA：{{ edu.gpa }}</div>
                <div v-if="edu.description">{{ edu.description }}</div>
              </div>
            </div>

            <div v-for="(exp, i) in detail.experience" :key="'exp' + i" class="parse-block">
              <div class="pb-head">
                <span class="pb-title">工作经历 · {{ exp.company_name || '未填写公司' }}</span>
                <span class="pb-sub">{{ [exp.position_name, exp.is_internship ? '实习' : '全职', rangeText(exp.start_date, exp.end_date)].filter(Boolean).join(' · ') }}</span>
              </div>
              <div v-if="exp.description" class="pb-body">{{ exp.description }}</div>
            </div>

            <div v-for="(p, i) in detail.project" :key="'prj' + i" class="parse-block">
              <div class="pb-head">
                <span class="pb-title">项目经历 · {{ p.project_name || '未填写项目' }}</span>
                <span class="pb-sub">{{ [p.role_name, rangeText(p.start_date, p.end_date)].filter(Boolean).join(' · ') }}</span>
                <span v-if="p.tech_stack" class="chip chip-brand">{{ p.tech_stack }}</span>
              </div>
              <div class="pb-body">
                <div v-if="p.description">{{ p.description }}</div>
                <div v-if="p.my_contribution" style="margin-top: 4px">我的贡献：{{ p.my_contribution }}</div>
                <div v-if="p.result_metric" style="margin-top: 4px">成果指标：{{ p.result_metric }}</div>
              </div>
            </div>

            <div v-for="(a, i) in detail.award" :key="'awd' + i" class="parse-block">
              <div class="pb-head">
                <span class="pb-title">获奖 · {{ a.award_name || '未填写奖项' }}</span>
                <span class="pb-sub">{{ [a.issuer, a.award_type, fmtDate(a.award_date)].filter(Boolean).join(' · ') }}</span>
              </div>
            </div>

            <template v-if="detail.skill.length">
              <div class="sep"></div>
              <div class="t-sm strong mb8">技能标签</div>
              <div class="row wrap" style="gap: 8px">
                <span v-for="(s, i) in detail.skill" :key="'skl' + i" class="chip" :class="i < 3 ? 'chip-brand' : ''">
                  {{ s.skill_name }}<template v-if="s.proficiency"> · {{ s.proficiency }}</template>
                </span>
              </div>
            </template>
          </template>
        </template>

        <!-- ---------- 编辑模式 ---------- -->
        <template v-else>
          <div class="grid g3">
            <div class="field">
              <label>简历名称</label>
              <input v-model="formData.resume_name" class="input" type="text" placeholder="请输入简历名称" />
            </div>
            <div class="field">
              <label>文件类型</label>
              <input :value="formData.file_type || ''" class="input" type="text" disabled />
            </div>
            <div class="field">
              <label>默认简历</label>
              <label class="checkbox" style="margin-top: 8px">
                <input v-model="formData.is_default" type="checkbox" /> 设为默认简历
              </label>
            </div>
          </div>

          <div class="sep"></div>

          <!-- 教育经历 -->
          <div class="row-between mb8">
            <span class="t-sm strong">教育经历（{{ formData.education.length }}）</span>
            <button class="btn btn-sm" @click="addItem('education')">＋ 添加</button>
          </div>
          <div v-for="(edu, i) in formData.education" :key="'e' + i" class="parse-block">
            <div class="grid g3">
              <div class="field"><label>学校名称</label><input v-model="edu.school_name" class="input" type="text" /></div>
              <div class="field"><label>专业</label><input v-model="edu.major_name" class="input" type="text" /></div>
              <div class="field"><label>学位</label><input v-model="edu.degree" class="input" type="text" /></div>
              <div class="field"><label>开始时间</label><input v-model="edu.start_date" class="input" type="text" placeholder="YYYY-MM" /></div>
              <div class="field"><label>结束时间</label><input v-model="edu.end_date" class="input" type="text" placeholder="YYYY-MM" /></div>
              <div class="field"><label>GPA</label><input v-model="edu.gpa" class="input" type="text" /></div>
            </div>
            <div class="field"><label>描述</label><textarea v-model="edu.description" class="input" rows="2"></textarea></div>
            <button class="btn btn-sm btn-danger" @click="removeItem('education', i)">删除该条</button>
          </div>

          <!-- 工作经历 -->
          <div class="row-between mb8 mt16">
            <span class="t-sm strong">工作 / 实习经历（{{ formData.experience.length }}）</span>
            <button class="btn btn-sm" @click="addItem('experience')">＋ 添加</button>
          </div>
          <div v-for="(exp, i) in formData.experience" :key="'x' + i" class="parse-block">
            <div class="grid g3">
              <div class="field"><label>公司名称</label><input v-model="exp.company_name" class="input" type="text" /></div>
              <div class="field"><label>职位</label><input v-model="exp.position_name" class="input" type="text" /></div>
              <div class="field"><label>行业</label><input v-model="exp.industry" class="input" type="text" /></div>
              <div class="field"><label>开始时间</label><input v-model="exp.start_date" class="input" type="text" placeholder="YYYY-MM" /></div>
              <div class="field"><label>结束时间</label><input v-model="exp.end_date" class="input" type="text" placeholder="至今留空" /></div>
              <div class="field">
                <label>是否实习</label>
                <label class="checkbox" style="margin-top: 8px">
                  <input v-model="exp.is_internship" type="checkbox" /> 实习岗位
                </label>
              </div>
            </div>
            <div class="field"><label>工作内容描述</label><textarea v-model="exp.description" class="input" rows="2"></textarea></div>
            <button class="btn btn-sm btn-danger" @click="removeItem('experience', i)">删除该条</button>
          </div>

          <!-- 项目经历 -->
          <div class="row-between mb8 mt16">
            <span class="t-sm strong">项目经历（{{ formData.project.length }}）</span>
            <button class="btn btn-sm" @click="addItem('project')">＋ 添加</button>
          </div>
          <div v-for="(p, i) in formData.project" :key="'p' + i" class="parse-block">
            <div class="grid g3">
              <div class="field"><label>项目名称</label><input v-model="p.project_name" class="input" type="text" /></div>
              <div class="field"><label>担任角色</label><input v-model="p.role_name" class="input" type="text" /></div>
              <div class="field"><label>技术栈</label><input v-model="p.tech_stack" class="input" type="text" /></div>
              <div class="field"><label>开始时间</label><input v-model="p.start_date" class="input" type="text" placeholder="YYYY-MM" /></div>
              <div class="field"><label>结束时间</label><input v-model="p.end_date" class="input" type="text" placeholder="至今留空" /></div>
              <div class="field"><label>成果指标</label><input v-model="p.result_metric" class="input" type="text" /></div>
            </div>
            <div class="field"><label>项目描述</label><textarea v-model="p.description" class="input" rows="2"></textarea></div>
            <div class="field"><label>我的贡献</label><textarea v-model="p.my_contribution" class="input" rows="2"></textarea></div>
            <button class="btn btn-sm btn-danger" @click="removeItem('project', i)">删除该条</button>
          </div>

          <!-- 技能 -->
          <div class="row-between mb8 mt16">
            <span class="t-sm strong">技能（{{ formData.skill.length }}）</span>
            <button class="btn btn-sm" @click="addItem('skill')">＋ 添加</button>
          </div>
          <div v-for="(s, i) in formData.skill" :key="'s' + i" class="row" style="gap: 10px; margin-bottom: 10px">
            <div class="field" style="flex: 1; margin-bottom: 0"><input v-model="s.skill_name" class="input" type="text" placeholder="技能名称" /></div>
            <div class="field" style="flex: 1; margin-bottom: 0"><input v-model="s.proficiency" class="input" type="text" placeholder="熟练度，如：熟练" /></div>
            <div class="field" style="flex: 1; margin-bottom: 0"><input v-model="s.category" class="input" type="text" placeholder="分类（选填）" /></div>
            <button class="btn btn-sm btn-danger" @click="removeItem('skill', i)">删除</button>
          </div>

          <!-- 获奖 -->
          <div class="row-between mb8 mt16">
            <span class="t-sm strong">获奖（{{ formData.award.length }}）</span>
            <button class="btn btn-sm" @click="addItem('award')">＋ 添加</button>
          </div>
          <div v-for="(a, i) in formData.award" :key="'a' + i" class="parse-block">
            <div class="grid g3">
              <div class="field"><label>奖项名称</label><input v-model="a.award_name" class="input" type="text" /></div>
              <div class="field"><label>颁发机构</label><input v-model="a.issuer" class="input" type="text" /></div>
              <div class="field"><label>奖项类型</label><input v-model="a.award_type" class="input" type="text" /></div>
              <div class="field"><label>获奖时间</label><input v-model="a.award_date" class="input" type="text" placeholder="YYYY-MM" /></div>
            </div>
            <button class="btn btn-sm btn-danger" @click="removeItem('award', i)">删除该条</button>
          </div>
        </template>
      </div>
    </div>

    <!-- ============ 简历诊断 ============ -->
    <div class="card">
      <div class="card-head">
        <h3>简历诊断</h3>
        <span class="sub">{{ diagnosisResult ? (userStore.isVip ? '完整版（会员）' : '简版（免费版）') : '尚未生成' }}</span>
        <div class="right">
          <span v-if="diagnosisResult?.total_score != null" class="badge badge-warn">综合评分 {{ diagnosisResult.total_score }}</span>
          <button class="btn btn-sm" :disabled="diagnosing || !detail" @click="handleDiagnose">
            {{ diagnosing ? '诊断中…' : (diagnosisResult ? '重新诊断' : '立即诊断') }}
          </button>
        </div>
      </div>
      <div class="card-body" style="padding-top: 6px">
        <div v-if="diagnosing && !diagnosisResult" class="empty">
          <div class="ic">◌</div>
          <p>诊断中…</p>
        </div>

        <div v-else-if="!diagnosisResult" class="empty">
          <div class="ic">◔</div>
          <p>还没有诊断报告，点击按钮生成简历诊断</p>
          <button class="btn btn-sm btn-primary mt12" :disabled="!detail" @click="handleDiagnose">立即诊断</button>
        </div>

        <template v-else>
          <div class="row wrap" style="gap: 8px">
            <span class="chip">完整度 {{ diagnosisResult.completeness ?? '—' }}</span>
            <span class="chip">匹配度 {{ diagnosisResult.match_score ?? '—' }}</span>
            <span class="chip">表达 {{ diagnosisResult.expression ?? '—' }}</span>
            <span v-if="diagnosisResult.highlight_score != null" class="chip chip-ok">亮点 {{ diagnosisResult.highlight_score }}</span>
          </div>

          <div v-if="diagnosisResult.summary" class="notice mt16">
            <span class="ic">ⓘ</span>
            <div>{{ diagnosisResult.summary }}</div>
          </div>

          <div v-if="freeIssues.length" class="mt12">
            <div v-for="(item, idx) in freeIssues" :key="'f' + idx" class="diag-item">
              <div class="diag-ic" :class="severityClass(item.severity)">{{ severityIcon(item.severity) }}</div>
              <div style="min-width: 0">
                <div class="t-sm strong">
                  <span class="chip" :class="severityChip(item.severity)" style="margin-right: 6px">{{ severityText(item.severity) }}</span>
                  {{ item.problem_desc }}
                </div>
                <div v-if="item.original_text" class="t-sm muted" style="margin-top: 4px">原文：{{ item.original_text }}</div>
                <div v-if="item.suggestion" class="t-sm muted" style="margin-top: 2px">建议：{{ item.suggestion }}</div>
                <div v-if="item.rewritten_text" class="t-sm muted" style="margin-top: 2px">改写：{{ item.rewritten_text }}</div>
              </div>
            </div>
          </div>

          <div v-else-if="!vipIssues.length" class="empty" style="padding: 24px 0">
            <div class="ic">✓</div>
            <p>未发现明显问题，简历状态良好</p>
          </div>

          <div v-if="vipIssues.length" class="locked-mask mt16">
            <div class="lm-content">
              <div v-for="(item, idx) in vipIssues" :key="'v' + idx" class="diag-item">
                <div class="diag-ic" :class="severityClass(item.severity)">{{ severityIcon(item.severity) }}</div>
                <div>
                  <div class="t-sm strong">{{ item.problem_desc }}</div>
                  <div v-if="item.suggestion" class="t-sm muted" style="margin-top: 2px">建议：{{ item.suggestion }}</div>
                </div>
              </div>
            </div>
            <div class="lm-overlay">
              <span style="font-size: 22px">🔒</span>
              <div class="t-sm strong">完整版诊断为会员权益</div>
              <div class="t-xs muted">含逐段改写建议与能力缺口分析</div>
              <button class="btn btn-sm btn-primary mt8" @click="router.push('/membership')">升级查看完整诊断</button>
            </div>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import dayjs from 'dayjs'
import { toast } from '@/utils/ui'
import { useUserStore } from '@/stores/user'
import { getResume, updateResume, diagnoseResume } from '@/api/resume'
import type { ResumeDetail as ResumeDetailType, Diagnosis, DiagnosisIssue } from '@/api/resume'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const id = Number(route.params.id)

const detail = ref<ResumeDetailType | null>(null)
const form = ref<ResumeDetailType | null>(null)
const formData = computed(() => form.value as ResumeDetailType)
const loading = ref(false)
const editing = ref(false)
const saving = ref(false)

/* ---------------- 日期工具 ---------------- */
function fmtDate(d?: string) {
  return d ? dayjs(d).format('YYYY-MM') : ''
}
function rangeText(a?: string, b?: string) {
  const s = fmtDate(a)
  const e = fmtDate(b)
  if (!s && !e) return ''
  return `${s || '?'} ~ ${e || '至今'}`
}

/* ---------------- 状态辅助 ---------------- */
function statusText(status?: number) {
  if (status === 1) return '解析中'
  if (status === 2) return '结构化完成'
  if (status === 3) return '解析失败'
  return '未知'
}
function statusBadge(status?: number) {
  if (status === 1) return 'badge-warn'
  if (status === 2) return 'badge-ok badge-dot'
  if (status === 3) return 'badge-danger'
  return ''
}

const hasAnyContent = computed(() => {
  const d = detail.value
  if (!d) return false
  return !!(d.education.length || d.experience.length || d.project.length || d.skill.length || d.award.length)
})

/* ---------------- 动态数组增删 ---------------- */
type ArraySection = 'education' | 'experience' | 'project' | 'skill' | 'award'

function addItem(section: ArraySection) {
  if (!form.value) return
  const factories: Record<ArraySection, () => any> = {
    education: () => ({ school_name: '' }),
    experience: () => ({ company_name: '' }),
    project: () => ({ project_name: '' }),
    skill: () => ({ skill_name: '' }),
    award: () => ({ award_name: '' }),
  }
  ;(form.value[section] as any[]).push(factories[section]())
}

function removeItem(section: ArraySection, index: number) {
  if (!form.value) return
  ;(form.value[section] as any[]).splice(index, 1)
}

/* ---------------- 编辑切换 ---------------- */
function cloneDetail(d: ResumeDetailType): ResumeDetailType {
  return JSON.parse(JSON.stringify(d))
}

function enterEdit() {
  if (!detail.value) return
  form.value = cloneDetail(detail.value)
  editing.value = true
}

function cancelEdit() {
  editing.value = false
  form.value = null
}

async function save() {
  if (!form.value) return
  saving.value = true
  try {
    const res = (await updateResume(id, form.value)) as unknown as ResumeDetailType
    detail.value = res
    editing.value = false
    form.value = null
    toast('保存成功')
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    saving.value = false
  }
}

/* ---------------- 诊断 ---------------- */
const diagnosisResult = ref<Diagnosis | null>(null)
const diagnosing = ref(false)

const freeIssues = computed<DiagnosisIssue[]>(() => {
  const issues = diagnosisResult.value?.issues || []
  return issues.filter((i) => !i.is_vip_only || userStore.isVip)
})

const vipIssues = computed<DiagnosisIssue[]>(() => {
  if (userStore.isVip) return []
  return (diagnosisResult.value?.issues || []).filter((i) => i.is_vip_only)
})

function severityText(s: number) {
  if (s >= 3) return '严重'
  if (s === 2) return '中等'
  return '轻微'
}
function severityClass(s: number) {
  return s >= 3 ? 'bad' : 'warn'
}
function severityIcon(s: number) {
  return s >= 3 ? '×' : '!'
}
function severityChip(s: number) {
  if (s >= 3) return 'chip-danger'
  if (s === 2) return 'chip-warn'
  return ''
}

async function handleDiagnose() {
  diagnosing.value = true
  try {
    const res = (await diagnoseResume(id)) as unknown as Diagnosis
    diagnosisResult.value = res
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    diagnosing.value = false
  }
}

/* ---------------- 加载详情 ---------------- */
async function loadDetail() {
  loading.value = true
  try {
    const res = (await getResume(id)) as unknown as ResumeDetailType
    detail.value = res
    // 解析完成后自动拉取一次诊断，失败则保留空态由用户手动触发
    if (res.parse_status === 2) {
      handleDiagnose()
    }
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (!Number.isFinite(id) || id <= 0) {
    toast('简历 ID 无效')
    router.replace('/resume')
    return
  }
  loadDetail()
})
</script>
