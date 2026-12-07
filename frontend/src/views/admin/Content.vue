<template>
  <div class="page-inner wide">
    <div class="card">
      <div class="tabs" style="padding:0 12px">
        <button class="tab" :class="{ active: activeTab === 'dimensions' }" @click="activeTab = 'dimensions'">评分维度</button>
        <button class="tab" :class="{ active: activeTab === 'personas' }" @click="activeTab = 'personas'">面试人设</button>
        <button class="tab" :class="{ active: activeTab === 'voices' }" @click="activeTab = 'voices'">音色配置</button>
        <button class="tab" :class="{ active: activeTab === 'prompts' }" @click="activeTab = 'prompts'">Prompt 配置</button>
        <button class="tab" :class="{ active: activeTab === 'questions' }" @click="activeTab = 'questions'">题库管理</button>
      </div>

      <!-- ---------- 评分维度 ---------- -->
      <div class="tab-panel" :class="{ active: activeTab === 'dimensions' }">
        <table class="table">
          <thead><tr><th>编码</th><th>名称</th><th>权重</th><th>评分来源</th><th>描述</th><th>启用</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="d in dimensions" :key="d.id">
              <td class="mono">{{ d.dimension_code }}</td>
              <td class="strong">{{ d.dimension_name }}</td>
              <td class="mono">{{ d.weight != null ? d.weight + '%' : '—' }}</td>
              <td><span class="chip">{{ sourceMap[d.score_source] || d.score_source || '—' }}</span></td>
              <td class="t-xs muted" style="max-width:280px">{{ d.description || '—' }}</td>
              <td>
                <button class="switch" :class="{ on: !!d.enabled }" @click="onToggleDim(d, 'enabled', !d.enabled)"></button>
              </td>
              <td><button class="btn btn-sm" @click="onEditDim(d)">编辑</button></td>
            </tr>
            <tr v-if="!loadingDim && !dimensions.length"><td colspan="7"><div class="empty" style="padding:32px 16px"><div class="ic">▦</div><p>暂无维度配置</p></div></td></tr>
          </tbody>
        </table>
      </div>

      <!-- ---------- 面试人设 ---------- -->
      <div class="tab-panel" :class="{ active: activeTab === 'personas' }">
        <table class="table">
          <thead><tr><th>编码</th><th>名称</th><th>描述</th><th>权益</th><th>排序</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="p in personas" :key="p.id">
              <td class="mono">{{ p.persona_code }}</td>
              <td class="strong">{{ p.persona_name }}</td>
              <td class="t-xs muted" style="max-width:320px">{{ p.description || '—' }}</td>
              <td><span class="badge" :class="p.is_vip_only ? 'badge-warn' : 'badge-brand'">{{ p.is_vip_only ? 'VIP' : '免费' }}</span></td>
              <td class="mono">{{ p.sort_no ?? '—' }}</td>
              <td>
                <span class="badge badge-dot" :class="p.enabled ? 'badge-ok' : 'badge-danger'">
                  {{ p.enabled ? '启用' : '禁用' }}
                </span>
              </td>
            </tr>
            <tr v-if="!loadingP && !personas.length"><td colspan="6"><div class="empty" style="padding:32px 16px"><div class="ic">▦</div><p>暂无人设配置</p></div></td></tr>
          </tbody>
        </table>
      </div>

      <!-- ---------- 音色配置 ---------- -->
      <div class="tab-panel" :class="{ active: activeTab === 'voices' }">
        <table class="table">
          <thead><tr><th>编码</th><th>名称</th><th>性别</th><th>描述</th><th>权益</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="v in voices" :key="v.id">
              <td class="mono">{{ v.voice_code }}</td>
              <td class="strong">{{ v.voice_name }}</td>
              <td>{{ genderMap[v.gender] || v.gender || '—' }}</td>
              <td class="t-xs muted" style="max-width:320px">{{ v.description || '—' }}</td>
              <td><span class="badge" :class="v.is_vip_only ? 'badge-warn' : 'badge-brand'">{{ v.is_vip_only ? 'VIP' : '免费' }}</span></td>
              <td>
                <span class="badge badge-dot" :class="v.enabled ? 'badge-ok' : 'badge-danger'">
                  {{ v.enabled ? '启用' : '禁用' }}
                </span>
              </td>
            </tr>
            <tr v-if="!loadingV && !voices.length"><td colspan="6"><div class="empty" style="padding:32px 16px"><div class="ic">▦</div><p>暂无音色配置</p></div></td></tr>
          </tbody>
        </table>
      </div>

      <!-- ---------- Prompt 配置 ---------- -->
      <div class="tab-panel" :class="{ active: activeTab === 'prompts' }">
        <table class="table">
          <thead><tr><th>Key</th><th>版本</th><th>标题</th><th>灰度</th><th>状态</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="p in prompts" :key="p.id">
              <td class="mono">{{ p.prompt_key }}</td>
              <td class="mono">v{{ p.version }}</td>
              <td class="strong">{{ p.title || '—' }}</td>
              <td class="mono">{{ p.gray_ratio ?? 0 }}%</td>
              <td>
                <span class="badge badge-dot" :class="p.status === 1 ? 'badge-ok' : ''">
                  {{ p.status === 1 ? '启用' : '禁用' }}
                </span>
                <span v-if="p.gray_ratio > 0 && p.gray_ratio < 100" class="t-xs dim" style="margin-left:6px">
                  灰度中
                </span>
              </td>
              <td>
                <button class="btn btn-sm" @click="onTogglePrompt(p, p.status === 1 ? 0 : 1)">
                  {{ p.status === 1 ? '禁用' : '启用' }}
                </button>
              </td>
            </tr>
            <tr v-if="!loadingPr && !prompts.length"><td colspan="6"><div class="empty" style="padding:32px 16px"><div class="ic">▦</div><p>暂无 Prompt 配置</p></div></td></tr>
          </tbody>
        </table>
      </div>

      <!-- ---------- 题库管理 ---------- -->
      <div class="tab-panel" :class="{ active: activeTab === 'questions' }">
        <div style="padding:14px 16px 0">
          <button class="btn btn-primary btn-sm" @click="onAddQuestion">＋ 新增题目</button>
        </div>
        <table class="table">
          <thead><tr><th>ID</th><th>岗位</th><th>阶段</th><th>难度</th><th>题目内容</th><th>考点</th></tr></thead>
          <tbody>
            <tr v-for="q in questions" :key="q.id">
              <td class="mono">{{ q.id }}</td>
              <td>{{ q.job_title || '通用' }}</td>
              <td><span class="chip chip-brand">{{ stageMap[q.stage] || q.stage }}</span></td>
              <td><span class="chip">{{ difficultyMap[q.difficulty] || q.difficulty }}</span></td>
              <td class="t-sm" style="max-width:420px">{{ q.content }}</td>
              <td class="t-xs muted">{{ q.exam_point || '—' }}</td>
            </tr>
            <tr v-if="!loadingQ && !questions.length"><td colspan="6"><div class="empty" style="padding:32px 16px"><div class="ic">▦</div><p>暂无题目</p></div></td></tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ---------- 编辑维度弹窗 ---------- -->
    <div v-if="dimVisible" class="modal-mask show" @click.self="dimVisible = false">
      <div class="modal">
        <div class="modal-head"><h3>编辑评分维度</h3></div>
        <div class="modal-body" v-if="editDim">
          <div class="field">
            <label>维度名称</label>
            <input class="input" v-model="editDim.dimension_name" />
          </div>
          <div class="field">
            <label>权重（%）</label>
            <input class="input" type="number" min="0" max="100" v-model.number="editDim.weight" />
          </div>
          <div class="field">
            <label>评分来源</label>
            <select class="input" v-model="editDim.score_source">
              <option value="llm">LLM</option>
              <option value="hybrid">混合</option>
              <option value="rule">规则</option>
            </select>
          </div>
          <div class="field">
            <label>描述</label>
            <textarea class="input" rows="3" v-model="editDim.description"></textarea>
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="dimVisible = false">取消</button>
          <button class="btn btn-primary" :disabled="savingDim" @click="onSaveDim">
            {{ savingDim ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- ---------- 新增题目弹窗 ---------- -->
    <div v-if="qVisible" class="modal-mask show" @click.self="qVisible = false">
      <div class="modal">
        <div class="modal-head"><h3>新增题目</h3></div>
        <div class="modal-body">
          <div class="field">
            <label>岗位</label>
            <input class="input" v-model="newQ.job_title" placeholder="如：前端工程师 或 通用" />
          </div>
          <div class="field">
            <label>阶段</label>
            <select class="input" v-model="newQ.stage">
              <option value="P1">开场</option>
              <option value="P2">简历深挖</option>
              <option value="P3">专业能力</option>
              <option value="P4">行为面试</option>
              <option value="P5">反向提问</option>
            </select>
          </div>
          <div class="field">
            <label>难度</label>
            <select class="input" v-model="newQ.difficulty">
              <option value="junior">初级</option>
              <option value="mid">中级</option>
              <option value="senior">高级</option>
            </select>
          </div>
          <div class="field">
            <label>题目内容</label>
            <textarea class="input" rows="3" v-model="newQ.content"></textarea>
          </div>
          <div class="field">
            <label>考点</label>
            <input class="input" v-model="newQ.exam_point" />
          </div>
        </div>
        <div class="modal-foot">
          <button class="btn" @click="qVisible = false">取消</button>
          <button class="btn btn-primary" :disabled="savingQ" @click="onSaveQuestion">
            {{ savingQ ? '提交中…' : '新增' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import request from '@/api/request'
import { toast } from '@/utils/ui'

const activeTab = ref('dimensions')

const loadingDim = ref(false), loadingP = ref(false), loadingV = ref(false)
const loadingPr = ref(false), loadingQ = ref(false)
const savingDim = ref(false), savingQ = ref(false)

const dimensions = ref<any[]>([])
const personas = ref<any[]>([])
const voices = ref<any[]>([])
const prompts = ref<any[]>([])
const questions = ref<any[]>([])

const dimVisible = ref(false)
const editDim = ref<any>(null)
const qVisible = ref(false)
const newQ = reactive({
  job_title: '通用', stage: 'P1', difficulty: 'junior',
  content: '', exam_point: '',
})

const sourceMap: Record<string, string> = { llm: 'LLM', hybrid: '混合', rule: '规则' }
const genderMap: Record<string, string> = { male: '男', female: '女', neutral: '中性' }
const stageMap: Record<string, string> = {
  P1: '开场', P2: '简历深挖', P3: '专业能力', P4: '行为面试', P5: '反向提问',
}
const difficultyMap: Record<string, string> = { junior: '初级', mid: '中级', senior: '高级' }

async function loadDims() {
  loadingDim.value = true
  try {
    dimensions.value = (await request.get('/admin/dimensions') as any) || []
  } catch { toast('评分维度加载失败') }
  finally { loadingDim.value = false }
}
async function loadPersonas() {
  loadingP.value = true
  try {
    personas.value = (await request.get('/admin/personas') as any) || []
  } catch { toast('面试人设加载失败') }
  finally { loadingP.value = false }
}
async function loadVoices() {
  loadingV.value = true
  try {
    voices.value = (await request.get('/admin/voices') as any) || []
  } catch { toast('音色配置加载失败') }
  finally { loadingV.value = false }
}
async function loadPrompts() {
  loadingPr.value = true
  try {
    prompts.value = (await request.get('/admin/prompts') as any) || []
  } catch { toast('Prompt 配置加载失败') }
  finally { loadingPr.value = false }
}
async function loadQuestions() {
  loadingQ.value = true
  try {
    const r: any = await request.get('/content/questions', { params: { page: 1, page_size: 50 } })
    questions.value = r.list || []
  } catch { toast('题库加载失败') }
  finally { loadingQ.value = false }
}

async function onToggleDim(record: any, key: string, v: boolean) {
  try {
    await request.put(`/admin/dimensions/${record.id}`, { [key]: v ? 1 : 0 })
    record[key] = v ? 1 : 0
    toast(v ? '已启用' : '已禁用')
  } catch {
    toast('操作失败，请重试')
    loadDims()
  }
}

function onEditDim(record: any) {
  editDim.value = { ...record }
  dimVisible.value = true
}

async function onSaveDim() {
  savingDim.value = true
  try {
    await request.put(`/admin/dimensions/${editDim.value.id}`, {
      dimension_name: editDim.value.dimension_name,
      weight: editDim.value.weight,
      description: editDim.value.description,
      score_source: editDim.value.score_source,
    })
    toast('保存成功')
    dimVisible.value = false
    loadDims()
  } catch {
    toast('保存失败，请重试')
  } finally {
    savingDim.value = false
  }
}

async function onTogglePrompt(record: any, status: number) {
  try {
    await request.put(`/admin/prompts/${record.id}/status`, { status })
    record.status = status
    toast(status === 1 ? '已启用' : '已禁用')
  } catch {
    toast('操作失败，请重试')
    loadPrompts()
  }
}

function onAddQuestion() {
  Object.assign(newQ, { job_title: '通用', stage: 'P1', difficulty: 'junior', content: '', exam_point: '' })
  qVisible.value = true
}

async function onSaveQuestion() {
  if (!newQ.content.trim()) {
    toast('请填写题目内容')
    return
  }
  savingQ.value = true
  try {
    await request.post('/admin/questions', { ...newQ })
    toast('新增成功')
    qVisible.value = false
    loadQuestions()
  } catch {
    toast('新增失败，请重试')
  } finally {
    savingQ.value = false
  }
}

onMounted(() => {
  loadDims()
  loadPersonas()
  loadVoices()
  loadPrompts()
  loadQuestions()
})
</script>
