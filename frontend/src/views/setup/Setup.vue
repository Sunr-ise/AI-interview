<template>
  <div class="page-inner narrow">
    <!-- ============ 步骤条 ============ -->
    <div class="card">
      <div class="card-body" style="padding: 14px 18px">
        <div class="row" style="gap: 0">
          <div class="row" style="gap: 8px; flex: 1">
            <span class="step-no" :class="{ on: stepOn(1) }">1</span>
            <span class="t-sm" :class="stepOn(1) ? 'strong' : ''" :style="!stepOn(1) ? 'color:var(--ink-400)' : ''">选择简历</span>
          </div>
          <div class="step-line" :class="{ on: stepOn(2) }"></div>
          <div class="row" style="gap: 8px; flex: 1">
            <span class="step-no" :class="{ on: stepOn(2) }">2</span>
            <span class="t-sm" :class="stepOn(2) ? 'strong' : ''" :style="!stepOn(2) ? 'color:var(--ink-400)' : ''">选择岗位</span>
          </div>
          <div class="step-line" :class="{ on: stepOn(3) }"></div>
          <div class="row" style="gap: 8px; flex: 1">
            <span class="step-no" :class="{ on: stepOn(3) }">3</span>
            <span class="t-sm" :class="stepOn(3) ? 'strong' : ''" :style="!stepOn(3) ? 'color:var(--ink-400)' : ''">配置面试官</span>
          </div>
          <div class="step-line" :class="{ on: stepOn(4) }"></div>
          <div class="row" style="gap: 8px; flex: 1">
            <span class="step-no" :class="{ on: stepOn(4) }">4</span>
            <span class="t-sm" :class="stepOn(4) ? 'strong' : ''" :style="!stepOn(4) ? 'color:var(--ink-400)' : ''">开始面试</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ ① 选择简历 ============ -->
    <div class="card mt16">
      <div class="card-head"><h3>① 选择本场使用的简历</h3></div>
      <div class="card-body">
        <div v-if="resumeLoading" class="empty" style="padding: 28px 0">
          <div class="ic">◌</div><p>简历加载中…</p>
        </div>
        <div v-else-if="!resumes.length" class="empty" style="padding: 28px 0">
          <div class="ic">▤</div>
          <p>还没有可用简历，请先上传并等待解析完成</p>
          <button class="btn btn-sm btn-primary mt12" @click="router.push('/resume')">去上传简历</button>
        </div>
        <div v-else class="grid g3">
          <div
            v-for="r in resumes"
            :key="r.id"
            class="opt-card"
            :class="{ active: form.resume_id === r.id, disabled: r.parse_status !== 2 }"
            @click="selectResume(r)"
          >
            <div class="oc-title">{{ r.resume_name }}</div>
            <div class="oc-desc">
              {{ r.created_at ? fmtDate(r.created_at) + ' 上传' : '刚刚上传' }}<br />
              {{ r.parse_status === 2 ? '解析完成，可用于面试' : r.parse_status === 1 ? '解析中，暂时不可选' : '解析失败，请重新上传' }}
            </div>
            <div v-if="r.parse_status === 2" class="oc-check">✓</div>
          </div>
          <div
            class="opt-card"
            style="border-style: dashed; display: flex; align-items: center; justify-content: center; min-height: 78px"
            @click="router.push('/resume')"
          >
            <span class="t-sm muted">＋ 上传新简历</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ ② 选择岗位 ============ -->
    <div class="card mt16">
      <div class="card-head">
        <h3>② 选择目标岗位</h3>
        <div class="right"><button class="btn btn-sm" @click="openNewJobModal">＋ 新建岗位 JD</button></div>
      </div>
      <div class="card-body">
        <div v-if="jobLoading" class="empty" style="padding: 28px 0">
          <div class="ic">◌</div><p>岗位加载中…</p>
        </div>
        <div v-else class="grid g2">
          <div
            v-for="j in jobs"
            :key="j.id"
            class="opt-card"
            :class="{ active: form.job_target_id === j.id }"
            @click="form.job_target_id = j.id"
          >
            <div class="oc-title">{{ j.job_title }}</div>
            <div class="oc-desc">
              {{ [j.company_name, j.industry, j.city].filter(Boolean).join(' · ') || '未填写公司与行业' }}
            </div>
            <div class="oc-check">✓</div>
          </div>
          <div class="opt-card" :class="{ active: !form.job_target_id }" @click="form.job_target_id = undefined">
            <div class="oc-title">不指定岗位</div>
            <div class="oc-desc">按通用题库流程提问，适合泛化练习</div>
            <div class="oc-check">✓</div>
          </div>
        </div>
      </div>
    </div>

    <!-- ============ ③ 配置 AI 面试官 ============ -->
    <div class="card mt16">
      <div class="card-head">
        <h3>③ 配置 AI 面试官</h3>
        <span class="sub">人设与难度将注入 System Prompt，影响提问语气与专业深度</span>
      </div>
      <div class="card-body">
        <div class="t-sm strong mb8">面试官人设</div>
        <div v-if="optionLoading" class="empty" style="padding: 24px 0"><div class="ic">◌</div><p>配置加载中…</p></div>
        <div v-else class="grid g4">
          <div
            v-for="p in personas"
            :key="p.id"
            class="opt-card"
            :class="{ active: form.persona_code === p.persona_code, disabled: p.is_vip_only && !userStore.isVip }"
            @click="selectPersona(p)"
          >
            <div class="oc-title">{{ p.persona_name }}</div>
            <div class="oc-desc">{{ p.description || '暂无描述' }}</div>
            <div v-if="p.is_vip_only && !userStore.isVip" class="oc-lock">🔒 会员</div>
            <div v-else class="oc-check">✓</div>
          </div>
        </div>

        <div class="sep"></div>
        <div class="t-sm strong mb8">难度等级</div>
        <div class="grid g3">
          <div
            v-for="d in difficultyOptions"
            :key="d.value"
            class="opt-card"
            :class="{ active: form.difficulty === d.value }"
            @click="form.difficulty = d.value"
          >
            <div class="oc-title">{{ d.label }}</div>
            <div class="oc-desc">{{ d.desc }}</div>
            <div class="oc-check">✓</div>
          </div>
        </div>

        <div class="sep"></div>
        <div class="t-sm strong mb8">播报音色</div>
        <div v-if="!optionLoading && voices.length" class="grid g4">
          <div
            v-for="v in voices"
            :key="v.id"
            class="opt-card"
            :class="{ active: form.voice_code === v.voice_code, disabled: v.is_vip_only && !userStore.isVip }"
            @click="selectVoice(v)"
          >
            <div class="oc-title">{{ v.voice_name }}</div>
            <div class="oc-desc">{{ v.gender === 'male' ? '男声' : '女声' }} · 标准普通话</div>
            <div v-if="v.is_vip_only && !userStore.isVip" class="oc-lock">🔒 会员</div>
            <div v-else class="oc-check">✓</div>
          </div>
        </div>
        <div v-else class="t-sm muted">音色配置加载中或暂不可用，可直接开始面试。</div>
      </div>
    </div>

    <!-- ============ ④ 设备检测与额度 ============ -->
    <div class="card mt16">
      <div class="card-head"><h3>④ 设备检测与额度校验</h3></div>
      <div class="card-body">
        <div class="grid g2">
          <div class="mic-test">
            <div class="row-between">
              <span class="t-sm strong">麦克风检测</span>
              <span class="badge badge-ok badge-dot">设备正常</span>
            </div>
            <div class="mic-wave mt12" style="height: 34px">
              <i v-for="n in 12" :key="n" :style="{ animationDelay: (n % 5) * 0.07 + 's' }"></i>
            </div>
            <div class="t-xs muted mt8">浏览器音频能力已就绪；当前版本使用文字作答，语音对练即将开放。</div>
          </div>
          <div class="mic-test">
            <div class="row-between">
              <span class="t-sm strong">额度校验</span>
              <span class="badge" :class="quota && quota.remaining > 0 ? 'badge-warn' : 'badge-danger'">
                {{ userStore.isVip ? '会员不限次' : (quota ? `剩余 ${quota.remaining} 次` : '额度查询中') }}
              </span>
            </div>
            <div class="mt12" style="font-size: 26px; font-weight: 650">
              <template v-if="userStore.isVip">不限<small style="font-size: 13px; color: var(--ink-400); font-weight: 500"> 会员权益</small></template>
              <template v-else-if="quota">{{ quota.remaining }} <small style="font-size: 13px; color: var(--ink-400); font-weight: 500">/ {{ quota.free_total }} 次免费额度</small></template>
              <template v-else>— <small style="font-size: 13px; color: var(--ink-400); font-weight: 500">额度查询中</small></template>
            </div>
            <div class="bar warn mt8"><i :style="{ width: quotaUsedPercent + '%' }"></i></div>
            <div class="t-xs muted mt8">
              本次将消耗 1 次额度。会员不限次，<a href="javascript:void(0)" @click="router.push('/membership')">查看套餐</a>
            </div>
          </div>
        </div>

        <div class="notice mt16">
          <span class="ic">ⓘ</span>
          <div>本场将按 <b>P1 开场 → P2 简历深挖 → P3 专业能力 → P4 行为面试 → P5 反向提问</b> 五个阶段进行，预计 10–12 题、15–25 分钟。单场超过 30 分钟将自动收尾并生成报告。</div>
        </div>
      </div>
    </div>

    <!-- ============ 底部操作 ============ -->
    <div class="row" style="justify-content: flex-end; gap: 12px; padding: 16px 0 24px">
      <button class="btn btn-lg" @click="toast('演示环境暂不支持保存草稿')">保存为草稿</button>
      <button class="btn btn-lg btn-primary" :disabled="!canSubmit || submitting" @click="startInterview">
        {{ submitting ? '正在创建面试…' : '开始面试（消耗 1 次额度）' }}
      </button>
    </div>

    <!-- ============ 弹窗：新建岗位 ============ -->
    <div v-if="newJobVisible" class="modal-mask" @click.self="closeNewJobModal">
      <div class="modal">
        <div class="modal-head"><h3>新建目标岗位</h3></div>
        <div class="modal-body">
          <div class="field">
            <label>岗位名称</label>
            <input v-model="njTitle" class="input" type="text" placeholder="如：前端工程师" />
          </div>
          <div class="field">
            <label>公司（选填）</label>
            <input v-model="njCompany" class="input" type="text" placeholder="如：字节跳动" />
          </div>
          <div class="field">
            <label>JD（职位描述，选填）</label>
            <textarea v-model="njJd" class="input" rows="5" placeholder="粘贴岗位职责与任职要求…"></textarea>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="closeNewJobModal">取消</button>
          <button class="btn btn-primary" :disabled="creatingJob" @click="submitNewJob">
            {{ creatingJob ? '保存中…' : '保存岗位' }}
          </button>
        </div>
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
import {
  listPersonas,
  listVoices,
  createSession,
  type Persona,
  type Voice,
  type CreateSessionIn,
} from '@/api/interview'
import { listResumes, type ResumeListItem } from '@/api/resume'
import { listJobs, createJob, type JobListItem } from '@/api/job'
import { getQuota } from '@/api/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const form = ref<CreateSessionIn>({
  resume_id: 0,
  job_target_id: undefined,
  persona_code: '',
  difficulty: 'mid',
  voice_code: '',
})

const resumes = ref<ResumeListItem[]>([])
const resumeLoading = ref(false)
const jobs = ref<JobListItem[]>([])
const jobLoading = ref(false)
const personas = ref<Persona[]>([])
const voices = ref<Voice[]>([])
const optionLoading = ref(false)
const submitting = ref(false)
const quota = ref<{ is_vip: boolean; free_total: number; free_used: number; remaining: number } | null>(null)

const difficultyOptions = [
  { value: 'junior', label: '初级', desc: '校园 / 实习，考察基础是否扎实' },
  { value: 'mid', label: '中级', desc: '1–3 年，考察独立负责能力' },
  { value: 'senior', label: '高级', desc: '3 年以上，考察架构与判断力' },
]

function fmtDate(d?: string) {
  return d ? dayjs(d).format('YYYY-MM-DD') : ''
}

/* ---------------- 步骤条状态 ---------------- */
function stepOn(n: number) {
  if (n === 1) return !!form.value.resume_id
  if (n === 2) return !!form.value.resume_id
  if (n === 3) return !!form.value.persona_code
  return canSubmit.value
}

const canSubmit = computed(
  () =>
    !!form.value.resume_id &&
    !!form.value.persona_code &&
    !!form.value.difficulty &&
    !!form.value.voice_code
)

const quotaUsedPercent = computed(() => {
  if (userStore.isVip) return 100
  if (!quota.value || !quota.value.free_total) return 0
  return Math.min(100, Math.round((quota.value.free_used / quota.value.free_total) * 100))
})

/* ---------------- 选择逻辑 ---------------- */
function selectResume(r: ResumeListItem) {
  if (r.parse_status !== 2) {
    toast(r.parse_status === 1 ? '该简历仍在解析中，请稍后再试' : '该简历解析失败，请重新上传')
    return
  }
  form.value.resume_id = r.id
}

function selectPersona(p: Persona) {
  if (p.is_vip_only && !userStore.isVip) {
    toast('该人设为会员专属，开通会员后即可使用')
    router.push('/membership')
    return
  }
  form.value.persona_code = p.persona_code
}

function selectVoice(v: Voice) {
  if (v.is_vip_only && !userStore.isVip) {
    toast('该音色为会员专属，开通会员后即可使用')
    router.push('/membership')
    return
  }
  form.value.voice_code = v.voice_code
}

/* ---------------- 新建岗位 ---------------- */
const newJobVisible = ref(false)
const creatingJob = ref(false)
const njTitle = ref('')
const njCompany = ref('')
const njJd = ref('')

function openNewJobModal() {
  njTitle.value = ''
  njCompany.value = ''
  njJd.value = ''
  newJobVisible.value = true
}
function closeNewJobModal() {
  newJobVisible.value = false
}

async function submitNewJob() {
  if (!njTitle.value.trim()) {
    toast('请填写岗位名称')
    return
  }
  creatingJob.value = true
  try {
    const created = (await createJob({
      job_title: njTitle.value.trim(),
      company_name: njCompany.value.trim() || undefined,
      jd_raw: njJd.value.trim() || undefined,
      source: 'manual',
      requirements: [],
    })) as unknown as { id?: number }
    toast('岗位已创建')
    newJobVisible.value = false
    const res = (await listJobs()) as unknown as JobListItem[]
    jobs.value = res || []
    if (created?.id) form.value.job_target_id = created.id
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    creatingJob.value = false
  }
}

/* ---------------- 开始面试 ---------------- */
async function startInterview() {
  if (!form.value.resume_id) {
    toast('请先选择一份已解析的简历')
    return
  }
  if (!form.value.persona_code) {
    toast('请选择面试官人设')
    return
  }
  if (!form.value.voice_code) {
    toast('请选择播报音色')
    return
  }
  submitting.value = true
  try {
    const payload: CreateSessionIn = {
      resume_id: form.value.resume_id,
      persona_code: form.value.persona_code,
      difficulty: form.value.difficulty,
      voice_code: form.value.voice_code,
    }
    if (form.value.job_target_id) {
      payload.job_target_id = form.value.job_target_id
    }
    const session = (await createSession(payload)) as unknown as { id?: number }
    if (session?.id) {
      toast('面试已创建，即将开始')
      router.push(`/interview/${session.id}`)
    } else {
      toast('面试创建失败，请稍后重试')
    }
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    submitting.value = false
  }
}

async function loadQuota() {
  try {
    const q = (await getQuota()) as unknown as {
      is_vip: boolean
      free_total: number
      free_used: number
      remaining: number
    }
    quota.value = q
  } catch {
    quota.value = null
  }
}

onMounted(async () => {
  resumeLoading.value = true
  jobLoading.value = true
  optionLoading.value = true
  try {
    resumes.value = ((await listResumes()) as unknown as ResumeListItem[]) || []
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    resumeLoading.value = false
  }
  try {
    jobs.value = ((await listJobs()) as unknown as JobListItem[]) || []
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    jobLoading.value = false
  }
  try {
    personas.value = ((await listPersonas()) as unknown as Persona[]) || []
  } catch {
    /* 错误已由请求拦截统一提示 */
  }
  try {
    voices.value = ((await listVoices()) as unknown as Voice[]) || []
    // 默认选中第一个非会员锁定音色
    if (!form.value.voice_code) {
      const freeVoice = voices.value.find((v) => !v.is_vip_only || userStore.isVip)
      if (freeVoice) form.value.voice_code = freeVoice.voice_code
    }
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    optionLoading.value = false
  }

  // 默认选中默认简历
  if (!form.value.resume_id) {
    const def = resumes.value.find((r) => r.is_default && r.parse_status === 2)
      || resumes.value.find((r) => r.parse_status === 2)
    if (def) form.value.resume_id = def.id
  }
  // 从简历页/岗位列表带过来的岗位预选
  const qJob = Number(route.query.job)
  if (Number.isFinite(qJob) && qJob > 0) {
    form.value.job_target_id = qJob
  }

  loadQuota()
})
</script>
