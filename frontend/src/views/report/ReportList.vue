<template>
  <div class="page-inner">
    <div class="row-between mb16">
      <h2 style="font-size:18px">我的报告</h2>
      <button class="btn btn-sm" :disabled="loading" @click="fetchList">↻ 刷新</button>
    </div>

    <div class="card">
      <div style="padding:0">
        <div v-if="loading" class="empty">
          <div class="ic">◌</div>
          <p>加载中…</p>
        </div>
        <div v-else-if="!dataSource.length" class="empty">
          <div class="ic">▦</div>
          <p>暂无评估报告，完成一场模拟面试后这里会生成报告</p>
          <button class="btn btn-primary btn-sm mt12" @click="$router.push('/setup')">发起第一场面试</button>
        </div>
        <table v-else class="table">
          <thead>
            <tr>
              <th>报告</th>
              <th>生成时间</th>
              <th>总分</th>
              <th style="width:200px">岗位匹配度</th>
              <th>状态</th>
              <th style="text-align:right">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="r in dataSource"
              :key="r.id"
              style="cursor:pointer"
              @click="goDetail(r)"
            >
              <td>
                <div class="strong">报告 #{{ r.report_no || r.id }}</div>
                <div v-if="r.summary" class="t-xs dim" style="max-width:280px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">
                  {{ r.summary }}
                </div>
              </td>
              <td class="mono">{{ fmtMin(r.generated_at || r.created_at) || '—' }}</td>
              <td>
                <span v-if="r.total_score != null" class="row" style="gap:8px">
                  <span class="badge" :class="gradeBadge(r.grade)">{{ r.grade || '—' }}</span>
                  <b class="mono">{{ r.total_score }}</b>
                </span>
                <span v-else class="dim">—</span>
              </td>
              <td>
                <div v-if="r.match_rate != null" class="row" style="gap:10px">
                  <div class="bar" :class="matchBar(r.match_rate)" style="flex:1">
                    <i :style="{ width: r.match_rate + '%' }"></i>
                  </div>
                  <span class="t-sm mono muted">{{ r.match_rate }}%</span>
                </div>
                <span v-else class="dim">—</span>
              </td>
              <td>
                <span class="badge badge-dot" :class="statusBadge(r.status)">{{ statusText(r.status) }}</span>
              </td>
              <td style="text-align:right" @click.stop>
                <button
                  v-if="r.status === 2"
                  class="btn btn-sm btn-ghost"
                  :disabled="retryingId === r.id"
                  @click="onRetry(r)"
                >↻ 重新生成</button>
                <button
                  v-if="r.status === 1"
                  class="btn btn-sm btn-ghost"
                  :disabled="exportingId === r.id"
                  @click="onExport(r)"
                >⇩ 导出 PDF</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="total > pageSize" class="row-between mt16">
      <span class="t-sm muted">共 {{ total }} 条 · 第 {{ page }} / {{ totalPages }} 页</span>
      <div class="row" style="gap:8px">
        <button class="btn btn-sm" :disabled="page <= 1 || loading" @click="goPage(page - 1)">← 上一页</button>
        <button class="btn btn-sm" :disabled="page >= totalPages || loading" @click="goPage(page + 1)">下一页 →</button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from '@/utils/ui'
import { listReports, retryReport, exportReport } from '@/api/report'
import type { ReportListItem } from '@/api/report'

const router = useRouter()

const loading = ref(false)
const retryingId = ref<number | null>(null)
const exportingId = ref<number | null>(null)
const dataSource = ref<ReportListItem[]>([])

const page = ref(1)
const pageSize = 10
const total = ref(0)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize)))

function gradeBadge(grade?: string) {
  switch (grade) {
    case 'A': return 'badge-ok'
    case 'B': return 'badge-brand'
    case 'C': return 'badge-warn'
    case 'D': return 'badge-danger'
    default: return ''
  }
}

function matchBar(rate?: number) {
  if (rate == null) return ''
  if (rate >= 80) return 'ok'
  if (rate >= 60) return 'warn'
  return 'danger'
}

function statusBadge(status: number) {
  switch (status) {
    case 0: return 'badge-brand'
    case 1: return 'badge-ok'
    case 2: return 'badge-danger'
    default: return ''
  }
}

function statusText(status: number) {
  return ['生成中', '已完成', '失败'][status] || '未知'
}

function fmtMin(t?: string) {
  if (!t) return ''
  return t.replace('T', ' ').slice(0, 16)
}

async function fetchList() {
  loading.value = true
  try {
    const res = await listReports(page.value, pageSize) as unknown as
      { total: number; list: ReportListItem[] }
    dataSource.value = res?.list || []
    total.value = res?.total || 0
  } catch {
    dataSource.value = []
    total.value = 0
    toast('报告列表加载失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

function goPage(p: number) {
  if (p < 1 || p > totalPages.value) return
  page.value = p
  fetchList()
}

function goDetail(record: ReportListItem) {
  router.push(`/report/${record.id}`)
}

async function onRetry(record: ReportListItem) {
  retryingId.value = record.id
  try {
    await retryReport(record.id)
    toast('已重新生成，请稍后刷新查看')
    await fetchList()
  } catch {
    // 错误已由请求拦截器统一提示
  } finally {
    retryingId.value = null
  }
}

async function onExport(record: ReportListItem) {
  exportingId.value = record.id
  try {
    await exportReport(record.id)
    toast('已加入导出队列，完成后可下载 PDF')
  } catch {
    // 错误已由请求拦截器统一提示
  } finally {
    exportingId.value = null
  }
}

onMounted(fetchList)
</script>
