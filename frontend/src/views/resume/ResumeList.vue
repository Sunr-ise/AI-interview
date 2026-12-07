<template>
  <div class="page-inner narrow">
    <!-- ============ 我的简历 ============ -->
    <div class="card">
      <div class="card-head">
        <h3>我的简历</h3>
        <div class="right">
          <span class="t-xs dim">
            {{ userStore.isVip ? `${resumes.length} 份（会员版）` : `${resumes.length} / ${FREE_RESUME_LIMIT} 份（免费版）` }}
          </span>
        </div>
      </div>
      <div class="card-body">
        <div v-if="loading" class="empty">
          <div class="ic">◌</div>
          <p>加载中…</p>
        </div>

        <template v-else>
          <div v-if="!resumes.length" class="empty">
            <div class="ic">▤</div>
            <p>还没有简历，点击下方上传第一份吧</p>
          </div>

          <div
            v-for="r in resumes"
            :key="r.id"
            class="resume-file"
            :class="{ active: r.is_default }"
            @click="goDetail(r.id)"
          >
            <div class="rf-ic">{{ extLabel(r.file_type) }}</div>
            <div class="rf-main">
              <div class="rf-title">{{ r.resume_name }}</div>
              <div class="rf-sub">
                {{ r.created_at ? fmtDate(r.created_at) : '刚刚上传' }} · {{ statusText(r.parse_status) }}<template v-if="r.is_default"> · 默认</template>
              </div>
              <div class="row" style="gap: 6px; margin-top: 7px" @click.stop>
                <button class="btn btn-sm" :disabled="r.is_default || settingId === r.id" @click="handleSetDefault(r.id)">
                  {{ settingId === r.id ? '设置中…' : '设为默认' }}
                </button>
                <button class="btn btn-sm" :disabled="diagnosingId === r.id" @click="handleDiagnose(r.id)">
                  {{ diagnosingId === r.id ? '诊断中…' : '简历诊断' }}
                </button>
                <button class="btn btn-sm btn-danger" :disabled="deletingId === r.id" @click="askDelete(r)">
                  {{ deletingId === r.id ? '删除中…' : '删除' }}
                </button>
              </div>
            </div>
            <span class="badge" :class="statusBadge(r.parse_status)">{{ statusText(r.parse_status) }}</span>
          </div>

          <div class="upload-zone" @click="openFilePicker">
            <div class="uz-ic">＋</div>
            <b>上传新简历</b>
            <span>支持 PDF / Word / 图片，单文件 ≤ 10MB</span>
          </div>

          <div v-if="!userStore.isVip" class="notice warn mt16" style="font-size: 12.5px">
            <span class="ic">ⓘ</span>
            <div>
              免费版仅可保存 {{ FREE_RESUME_LIMIT }} 份简历。
              <button class="btn btn-sm btn-outline-brand" style="height: 22px; padding: 0 8px; margin: 0 4px" @click="router.push('/membership')">升级会员</button>
              解锁不限份数与完整诊断。
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- ============ 目标岗位 ============ -->
    <div class="card">
      <div class="card-head">
        <h3>目标岗位</h3>
        <div class="right">
          <button class="btn btn-sm" @click="openNewJobModal">＋ 新建岗位</button>
        </div>
      </div>
      <div class="card-body" style="padding-top: 6px">
        <div v-if="jobsLoading" class="empty">
          <div class="ic">◌</div>
          <p>加载中…</p>
        </div>
        <div v-else-if="!jobs.length" class="empty">
          <div class="ic">◎</div>
          <p>还没有目标岗位，新建一个让面试更贴合 JD</p>
          <button class="btn btn-sm btn-primary mt12" @click="openNewJobModal">＋ 新建目标岗位</button>
        </div>
        <template v-else>
          <div v-for="j in jobs" :key="j.id" class="list-item">
            <div class="li-main">
              <div class="li-title">
                {{ j.job_title }}
                <span v-if="j.company_name" class="chip chip-brand" style="margin-left: 6px">{{ j.company_name }}</span>
              </div>
              <div class="li-sub">{{ jobSubText(j) }}</div>
            </div>
            <button class="btn btn-sm btn-outline-brand" @click="goSetupWithJob(j.id)">以此岗位发起面试</button>
          </div>
        </template>
      </div>
    </div>

    <!-- 隐藏文件输入：上传简历 -->
    <input
      ref="fileInputRef"
      type="file"
      accept=".pdf,.doc,.docx,.png,.jpg,.jpeg,.txt"
      style="display: none"
      @change="onFilePicked"
    />

    <!-- ============ 弹窗：上传简历 ============ -->
    <div v-if="uploadVisible" class="modal-mask" @click.self="cancelUpload">
      <div class="modal">
        <div class="modal-head"><h3>上传简历</h3></div>
        <div class="modal-body">
          <div class="upload-zone" style="cursor: default">
            <div class="uz-ic">▤</div>
            <b>{{ selectedFile?.name || '未选择文件' }}</b>
            <span>{{ selectedFile ? `大小约 ${(selectedFile.size / 1024 / 1024).toFixed(2)} MB` : '支持 PDF / Word / 图片，单文件 ≤ 10MB' }}</span>
          </div>
          <div class="field" style="margin-top: 14px">
            <label>简历名称（可选，留空则使用文件名）</label>
            <input v-model="uploadName" class="input" type="text" maxlength="50" placeholder="如：李明-前端工程师-3年" />
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="cancelUpload">取消</button>
          <button class="btn btn-primary" :disabled="uploading" @click="confirmUpload">
            {{ uploading ? '上传中…' : '上传并解析' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ============ 弹窗：删除确认 ============ -->
    <div v-if="deleteTarget" class="modal-mask" @click.self="deleteTarget = null">
      <div class="modal">
        <div class="modal-head"><h3>删除该简历？</h3></div>
        <div class="modal-body">
          <div class="notice danger mb12">
            <span class="ic">⚠</span>
            <div>简历及其解析结果、诊断记录将一并删除，<b>删除后不可恢复</b>。</div>
          </div>
          <div class="t-sm muted">即将删除：{{ deleteTarget.resume_name }}</div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="deleteTarget = null">取消</button>
          <button class="btn btn-danger" :disabled="deletingId !== null" @click="confirmDelete">确认删除</button>
        </div>
      </div>
    </div>

    <!-- ============ 弹窗：简历诊断结果 ============ -->
    <div v-if="diagnosisVisible && diagnosisResult" class="modal-mask" @click.self="diagnosisVisible = false">
      <div class="modal" style="max-width: 640px">
        <div class="modal-head">
          <h3>简历诊断结果</h3>
        </div>
        <div class="modal-body">
          <div class="row wrap" style="gap: 8px">
            <span class="badge badge-warn">综合评分 {{ diagnosisResult.total_score ?? '—' }}</span>
            <span class="chip">完整度 {{ diagnosisResult.completeness ?? '—' }}</span>
            <span class="chip">匹配度 {{ diagnosisResult.match_score ?? '—' }}</span>
            <span class="chip">表达 {{ diagnosisResult.expression ?? '—' }}</span>
            <span v-if="diagnosisResult.highlight_score != null" class="chip chip-ok">亮点 {{ diagnosisResult.highlight_score }}</span>
          </div>

          <div v-if="diagnosisResult.summary" class="notice mt12">
            <span class="ic">ⓘ</span>
            <div>{{ diagnosisResult.summary }}</div>
          </div>

          <div class="t-sm strong mt16 mb8">问题清单（{{ diagnosisResult.issues?.length || 0 }}）</div>

          <div v-if="!diagnosisResult.issues || !diagnosisResult.issues.length" class="empty" style="padding: 24px 0">
            <div class="ic">✓</div>
            <p>未发现明显问题，简历状态良好</p>
          </div>

          <template v-else>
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
        <div class="modal-foot">
          <button class="btn btn-primary" @click="diagnosisVisible = false">知道了</button>
        </div>
      </div>
    </div>

    <!-- ============ 弹窗：新建目标岗位 ============ -->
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
            <textarea v-model="njJd" class="input" rows="5" placeholder="粘贴岗位职责与任职要求，诊断与出题将更贴合该岗位…"></textarea>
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
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import { toast } from '@/utils/ui'
import { useUserStore } from '@/stores/user'
import {
  listResumes,
  uploadResume,
  setDefaultResume,
  deleteResume,
  diagnoseResume,
} from '@/api/resume'
import type { ResumeListItem, Diagnosis, DiagnosisIssue } from '@/api/resume'
import { listJobs, createJob } from '@/api/job'
import type { JobListItem } from '@/api/job'

const router = useRouter()
const userStore = useUserStore()

const FREE_RESUME_LIMIT = 2

const resumes = ref<ResumeListItem[]>([])
const loading = ref(false)
const jobs = ref<JobListItem[]>([])
const jobsLoading = ref(false)

/* ---------------- 展示辅助 ---------------- */
function fmtDate(d?: string) {
  return d ? dayjs(d).format('YYYY-MM-DD') : ''
}

function statusText(status: number) {
  if (status === 1) return '解析中'
  if (status === 2) return '已解析'
  if (status === 3) return '解析失败'
  return '未知'
}

function statusBadge(status: number) {
  if (status === 1) return 'badge-warn'
  if (status === 2) return 'badge-ok'
  if (status === 3) return 'badge-danger'
  return ''
}

function extLabel(fileType?: string) {
  const t = (fileType || '').toLowerCase()
  if (t.includes('pdf')) return 'PDF'
  if (t.includes('doc') || t.includes('word')) return 'DOC'
  if (t.includes('image') || t.includes('png') || t.includes('jpg') || t.includes('jpeg')) return 'IMG'
  if (t.includes('text') || t.includes('txt')) return 'TXT'
  return (t || 'FILE').slice(0, 4).toUpperCase()
}

function jobSubText(j: JobListItem) {
  return [j.industry, j.city, j.created_at ? fmtDate(j.created_at) + ' 创建' : '']
    .filter(Boolean)
    .join(' · ') || '暂无补充信息'
}

/* ---------------- 列表加载 ---------------- */
async function loadResumes() {
  loading.value = true
  try {
    const res = (await listResumes()) as unknown as ResumeListItem[]
    resumes.value = res || []
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    loading.value = false
  }
}

async function loadJobs() {
  jobsLoading.value = true
  try {
    const res = (await listJobs()) as unknown as JobListItem[]
    jobs.value = res || []
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    jobsLoading.value = false
  }
}

function goDetail(id: number) {
  router.push(`/resume/${id}`)
}

function goSetupWithJob(id: number) {
  router.push({ path: '/setup', query: { job: String(id) } })
}

/* ---------------- 上传 ---------------- */
const fileInputRef = ref<HTMLInputElement | null>(null)
const uploadVisible = ref(false)
const uploading = ref(false)
const uploadName = ref('')
const selectedFile = ref<File | null>(null)

function openFilePicker() {
  if (!userStore.isVip && resumes.value.length >= FREE_RESUME_LIMIT) {
    toast('免费版最多保存 2 份简历，升级会员可解锁不限份数')
    router.push('/membership')
    return
  }
  fileInputRef.value?.click()
}

function onFilePicked(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) {
    selectedFile.value = file
    if (!uploadName.value) uploadName.value = file.name.replace(/\.[^.]+$/, '')
    uploadVisible.value = true
  }
  input.value = ''
}

function cancelUpload() {
  uploadVisible.value = false
  selectedFile.value = null
  uploadName.value = ''
}

async function confirmUpload() {
  if (!selectedFile.value) {
    toast('请先选择简历文件')
    return
  }
  uploading.value = true
  try {
    await uploadResume(selectedFile.value, uploadName.value || undefined)
    toast('上传成功，正在解析中')
    cancelUpload()
    await loadResumes()
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    uploading.value = false
  }
}

/* ---------------- 设为默认 ---------------- */
const settingId = ref<number | null>(null)
async function handleSetDefault(id: number) {
  settingId.value = id
  try {
    await setDefaultResume(id)
    toast('已设为默认简历')
    await loadResumes()
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    settingId.value = null
  }
}

/* ---------------- 诊断 ---------------- */
const diagnosisVisible = ref(false)
const diagnosisResult = ref<Diagnosis | null>(null)
const diagnosingId = ref<number | null>(null)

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

async function handleDiagnose(id: number) {
  diagnosingId.value = id
  try {
    const res = (await diagnoseResume(id)) as unknown as Diagnosis
    diagnosisResult.value = res
    diagnosisVisible.value = true
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    diagnosingId.value = null
  }
}

/* ---------------- 删除 ---------------- */
const deleteTarget = ref<ResumeListItem | null>(null)
const deletingId = ref<number | null>(null)

function askDelete(r: ResumeListItem) {
  deleteTarget.value = r
}

async function confirmDelete() {
  const target = deleteTarget.value
  if (!target) return
  deletingId.value = target.id
  try {
    await deleteResume(target.id)
    toast('删除成功')
    deleteTarget.value = null
    await loadResumes()
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    deletingId.value = null
  }
}

/* ---------------- 新建目标岗位 ---------------- */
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
    await createJob({
      job_title: njTitle.value.trim(),
      company_name: njCompany.value.trim() || undefined,
      jd_raw: njJd.value.trim() || undefined,
      source: 'manual',
      requirements: [],
    })
    toast('岗位已创建')
    newJobVisible.value = false
    await loadJobs()
  } catch {
    /* 错误已由请求拦截统一提示 */
  } finally {
    creatingJob.value = false
  }
}

onMounted(() => {
  loadResumes()
  loadJobs()
})
</script>
