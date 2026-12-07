<template>
  <div class="page-inner narrow">
    <!-- ---------- 账号信息 ---------- -->
    <div class="card">
      <div class="card-head"><h3>账号信息</h3></div>
      <div class="card-body">
        <div class="row-between" style="padding:8px 0">
          <div class="row" style="gap:12px">
            <div class="brand-mark" style="width:44px;height:44px;font-size:18px;flex:0 0 44px">
              {{ avatarText }}
            </div>
            <div>
              <div class="t-sm strong">{{ profile.nickname || '未设置昵称' }}</div>
              <div class="t-xs muted mt8">{{ jobStatusText }} · {{ profile.target_industry || '未设置目标行业' }}</div>
            </div>
          </div>
          <button class="btn btn-sm" @click="openProfileModal">修改</button>
        </div>
        <div class="sep"></div>
        <div class="row-between" style="padding:8px 0">
          <div>
            <div class="t-sm strong">手机号</div>
            <div class="t-xs muted mt8">用于登录与重要通知</div>
          </div>
          <span class="t-sm mono">{{ phoneMasked || '未绑定' }}</span>
        </div>
        <div class="sep"></div>
        <div class="row-between" style="padding:8px 0">
          <div>
            <div class="t-sm strong">目标岗位 / 行业</div>
            <div class="t-xs muted mt8">影响题目生成与匹配度分析</div>
          </div>
          <div class="row">
            <span class="t-sm">{{ profile.target_industry || '未设置' }}</span>
            <button class="btn btn-sm" @click="openProfileModal">修改</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ---------- 授权管理 ---------- -->
    <div class="card mt16">
      <div class="card-head"><h3>授权管理</h3><span class="sub">可随时撤回，撤回后立即生效</span></div>
      <div class="card-body">
        <div v-for="c in consentViews" :key="c.type" class="auth-item">
          <div style="flex:1">
            <div class="t-sm strong">
              {{ c.name }}
              <span class="badge" :class="c.granted ? 'badge-ok' : ''">{{ c.granted ? '已授权' : '未授权' }}</span>
            </div>
            <div class="t-xs muted mt8">{{ c.desc }}</div>
            <div v-if="c.granted && c.grant_at" class="t-xs dim mt8">授权时间：{{ formatDate(c.grant_at) }}</div>
          </div>
          <button
            class="switch"
            :class="{ on: c.granted }"
            :title="c.granted ? '点击撤回' : '点击授权'"
            @click="onToggleConsent(c)"
          ></button>
        </div>
        <div class="auth-item">
          <div style="flex:1">
            <div class="t-sm strong">大模型调用脱敏 <span class="badge badge-brand">默认开启</span></div>
            <div class="t-xs muted mt8">送入大模型前自动剥离姓名、手机号、身份证、住址等直接标识符。</div>
          </div>
          <span class="t-xs dim">不可关闭</span>
        </div>
      </div>
    </div>

    <!-- ---------- 数据留存 ---------- -->
    <div class="card mt16">
      <div class="card-head"><h3>数据留存</h3></div>
      <div class="card-body" style="padding:0">
        <table class="table">
          <thead><tr><th>数据类型</th><th>保留策略</th><th>当前状态</th></tr></thead>
          <tbody>
            <tr>
              <td class="strong">简历原文与解析结果</td>
              <td>长期保存，直到你主动删除</td>
              <td><span class="badge badge-ok">可在简历管理中删除</span></td>
            </tr>
            <tr>
              <td class="strong">面试音频</td>
              <td>90 天后自动清理</td>
              <td><span class="badge badge-warn">到期自动清理</span></td>
            </tr>
            <tr>
              <td class="strong">转写文本</td>
              <td>长期保存（音频清理后仍可查看）</td>
              <td><span class="badge badge-ok">随报告保存</span></td>
            </tr>
            <tr>
              <td class="strong">评估报告</td>
              <td>长期保存</td>
              <td><span class="badge badge-ok">可在报告列表删除</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ---------- 消息通知 ---------- -->
    <div class="card mt16">
      <div class="card-head"><h3>消息通知</h3><span class="sub">共 {{ messages.length }} 条</span></div>
      <div class="card-body" style="padding:0">
        <table v-if="messages.length" class="table">
          <thead><tr><th>类型</th><th>内容</th><th>时间</th><th></th></tr></thead>
          <tbody>
            <tr v-for="m in messages" :key="m.id" @click="onReadMessage(m)" style="cursor:pointer">
              <td><span class="chip" :class="msgTypeChip[m.msg_type] || ''">{{ msgTypeMap[m.msg_type] || '系统' }}</span></td>
              <td>
                <div class="t-sm" :class="{ strong: !m.is_read }">{{ m.title }}</div>
                <div class="t-xs muted mt8">{{ m.content }}</div>
              </td>
              <td class="t-xs dim mono">{{ formatDate(m.created_at) }}</td>
              <td>
                <button v-if="m.biz_id && m.biz_type === 'report'" class="btn btn-sm" @click.stop="goReport(m.biz_id)">
                  查看报告
                </button>
                <span v-else-if="!m.is_read" class="badge badge-brand badge-dot">未读</span>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">
          <div class="ic">◉</div>
          <p>{{ loadingMessages ? '加载中…' : '暂无消息' }}</p>
        </div>
      </div>
    </div>

    <!-- ---------- 删除数据 ---------- -->
    <div class="card mt16" style="border-color:var(--danger-200)">
      <div class="card-head">
        <h3 style="color:var(--danger-600)">删除数据</h3>
        <span class="sub">删除后进入 7 天宽限期，逾期将物理删除且不可恢复</span>
      </div>
      <div class="card-body">
        <div class="row-between" style="padding:8px 0">
          <div>
            <div class="t-sm strong">删除指定简历</div>
            <div class="t-xs muted mt8">级联清理解析结果与关联考察点</div>
          </div>
          <button class="btn btn-sm btn-danger" @click="$router.push('/resume')">前往简历管理</button>
        </div>
        <div class="sep"></div>
        <div class="row-between" style="padding:8px 0">
          <div>
            <div class="t-sm strong" style="color:var(--danger-600)">删除全部个人数据</div>
            <div class="t-xs muted mt8">注销账号并清理所有简历、录音、报告、订单记录</div>
          </div>
          <button class="btn btn-sm btn-danger" @click="deleteVisible = true">申请删除</button>
        </div>
      </div>
    </div>

    <!-- ---------- 编辑资料弹窗 ---------- -->
    <div v-if="profileVisible" class="modal-mask show" @click.self="profileVisible = false">
      <div class="modal">
        <div class="modal-head"><h3>编辑资料</h3></div>
        <div class="modal-body">
          <div class="field">
            <label>头像</label>
            <div class="row" style="gap:12px">
              <div class="brand-mark" style="width:52px;height:52px;font-size:20px;flex:0 0 52px">
                {{ editForm.nickname?.charAt(0) || '?' }}
              </div>
              <label class="btn btn-sm" style="cursor:pointer">
                更换头像
                <input type="file" accept="image/*" style="display:none" @change="onUploadAvatar" />
              </label>
            </div>
          </div>
          <div class="field">
            <label>昵称</label>
            <input class="input" v-model="editForm.nickname" placeholder="请输入昵称" />
          </div>
          <div class="field">
            <label>求职状态</label>
            <select class="input" v-model="editForm.job_status">
              <option value="">请选择</option>
              <option value="student">在校生</option>
              <option value="fresh">应届毕业生</option>
              <option value="working">在职</option>
              <option value="gap">空窗期</option>
            </select>
          </div>
          <div class="field">
            <label>目标行业</label>
            <input class="input" v-model="editForm.target_industry" placeholder="如：互联网、金融" />
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="profileVisible = false">取消</button>
          <button class="btn btn-primary" :disabled="saving" @click="onSaveProfile">
            {{ saving ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ---------- 删除确认弹窗 ---------- -->
    <div v-if="deleteVisible" class="modal-mask show" @click.self="deleteVisible = false">
      <div class="modal">
        <div class="modal-head"><h3 style="color:var(--danger-600)">确认删除全部数据？</h3></div>
        <div class="modal-body">
          <div class="notice danger">
            <span class="ic">⚠</span>
            <div>提交后将进入 7 天宽限期，期间可联系客服撤回；逾期将物理删除且不可恢复。</div>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="deleteVisible = false">再想想</button>
          <button class="btn btn-danger" :disabled="deleting" @click="onConfirmDelete">
            {{ deleting ? '提交中…' : '确认申请删除' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from '@/utils/ui'
import { useUserStore } from '@/stores/user'
import { getProfile, updateProfile, getConsents, updateConsent, requestDeletion,
         listMessages, readMessage, uploadFile, type Message, type Consent } from '@/api/user'
import dayjs from 'dayjs'

const router = useRouter()
const userStore = useUserStore()

const saving = ref(false)
const deleting = ref(false)
const profileVisible = ref(false)
const deleteVisible = ref(false)

const profile = reactive<any>({ nickname: '', avatar_url: '', job_status: '', target_industry: '', phone: '' })
const editForm = reactive<any>({ nickname: '', avatar_url: '', job_status: '', target_industry: '' })
const consents = ref<Consent[]>([])
const messages = ref<Message[]>([])
const loadingMessages = ref(false)

const consentMeta: Record<string, { name: string; desc: string }> = {
  recording: { name: '录音授权', desc: '用于语音转写与表达分析。音频保留 90 天后自动清理。' },
  resume_process: { name: '简历处理授权', desc: '用于解析结构化信息与生成针对性问题。简历原文长期保存，可随时删除。' },
  auth_privacy: { name: '账号隐私授权', desc: '用于账号登录、身份验证与重要服务通知。' },
}

const consentViews = computed(() => {
  const meta = consentMeta
  return ['recording', 'resume_process', 'auth_privacy'].map(type => {
    const c = consents.value.find(x => x.consent_type === type)
    return {
      type,
      name: meta[type]?.name || type,
      desc: meta[type]?.desc || '',
      granted: !!c?.granted,
      grant_at: c?.grant_at,
    }
  })
})

const msgTypeMap: Record<string, string> = {
  report_done: '报告', system: '系统', quota: '额度',
}
const msgTypeChip: Record<string, string> = {
  report_done: 'chip-brand', system: 'chip-warn', quota: 'chip-ok',
}

const jobStatusMap: Record<string, string> = {
  student: '在校生', fresh: '应届毕业生', working: '在职', gap: '空窗期',
}
const jobStatusText = computed(() => jobStatusMap[profile.job_status] || '未设置求职状态')

const avatarText = computed(() => (profile.nickname || '用').charAt(0))

const phoneMasked = computed(() => {
  const p = profile.phone || (userStore.user as any)?.phone
  if (!p) return ''
  return String(p).replace(/^(\d{3})\d{4}(\d{4})$/, '$1****$2')
})

function formatDate(d?: string) {
  return d ? dayjs(d).format('YYYY-MM-DD HH:mm') : '—'
}

async function loadProfile() {
  try {
    const r: any = await getProfile()
    Object.assign(profile, r)
  } catch {}
}

function openProfileModal() {
  Object.assign(editForm, {
    nickname: profile.nickname || '',
    avatar_url: profile.avatar_url || '',
    job_status: profile.job_status || '',
    target_industry: profile.target_industry || '',
  })
  profileVisible.value = true
}

async function onSaveProfile() {
  if (!editForm.nickname?.trim()) {
    toast('请填写昵称')
    return
  }
  saving.value = true
  try {
    await updateProfile({
      nickname: editForm.nickname,
      avatar_url: editForm.avatar_url,
      job_status: editForm.job_status,
      target_industry: editForm.target_industry,
    })
    userStore.updateProfile({
      nickname: editForm.nickname,
      avatar_url: editForm.avatar_url,
      job_status: editForm.job_status,
    })
    Object.assign(profile, {
      nickname: editForm.nickname,
      avatar_url: editForm.avatar_url,
      job_status: editForm.job_status,
      target_industry: editForm.target_industry,
    })
    toast('保存成功')
    profileVisible.value = false
  } finally {
    saving.value = false
  }
}

async function onUploadAvatar(e: Event) {
  const file = (e.target as HTMLInputElement).files?.[0]
  if (!file) return
  try {
    const r: any = await uploadFile(file)
    editForm.avatar_url = r.url
    toast('头像已上传，保存后生效')
  } catch {
    toast('上传失败，请重试')
  }
}

async function loadConsents() {
  try {
    consents.value = (await getConsents()) as any
  } catch {}
}

async function onToggleConsent(c: { type: string; granted: boolean }) {
  const next = !c.granted
  try {
    await updateConsent(c.type, next)
    toast(next ? '已授权' : '已撤回授权')
    loadConsents()
  } catch {
    toast('操作失败，请重试')
  }
}

async function onConfirmDelete() {
  deleting.value = true
  try {
    await requestDeletion('all')
    toast('已提交删除申请，7 天宽限期内可联系客服撤回')
    deleteVisible.value = false
  } catch {
    toast('提交失败，请重试')
  } finally {
    deleting.value = false
  }
}

async function loadMessages() {
  loadingMessages.value = true
  try {
    const r: any = await listMessages(1, 50)
    messages.value = r.list || []
  } finally {
    loadingMessages.value = false
  }
}

async function onReadMessage(m: Message) {
  if (!m.is_read) {
    try {
      await readMessage(m.id)
      m.is_read = true
    } catch {}
  }
}

function goReport(id: number) {
  router.push(`/report/${id}`)
}

onMounted(() => {
  loadProfile()
  loadConsents()
  loadMessages()
})
</script>
