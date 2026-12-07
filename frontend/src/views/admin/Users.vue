<template>
  <div class="page-inner wide">
    <!-- ---------- 筛选 ---------- -->
    <div class="card">
      <div class="card-body">
        <div class="row wrap" style="gap:10px">
          <input
            class="input"
            style="width:220px"
            v-model="filters.keyword"
            placeholder="搜索昵称"
            @keyup.enter="onSearch"
          />
          <select class="input" style="width:150px" v-model="filters.role" @change="onSearch">
            <option value="">全部角色</option>
            <option value="free">免费用户</option>
            <option value="vip">VIP</option>
          </select>
          <select class="input" style="width:150px" v-model="filters.status" @change="onSearch">
            <option value="">全部状态</option>
            <option value="1">正常</option>
            <option value="2">封禁</option>
          </select>
          <button class="btn btn-primary btn-sm" @click="onSearch">查询</button>
        </div>
      </div>
    </div>

    <!-- ---------- 用户表 ---------- -->
    <div class="card mt16">
      <div class="card-body" style="padding:0">
        <table class="table">
          <thead>
            <tr>
              <th>ID</th><th>昵称</th><th>角色</th><th>状态</th>
              <th>求职状态</th><th>注册渠道</th><th>最后登录</th><th>注册时间</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in users" :key="u.id">
              <td class="mono">{{ u.id }}</td>
              <td class="strong">{{ u.nickname || '—' }}</td>
              <td>
                <span class="badge" :class="u.role === 'vip' ? 'badge-warn' : 'badge-brand'">
                  {{ u.role === 'vip' ? 'VIP' : '免费' }}
                </span>
              </td>
              <td>
                <span class="badge badge-dot" :class="u.status === 1 ? 'badge-ok' : 'badge-danger'">
                  {{ u.status === 1 ? '正常' : '封禁' }}
                </span>
              </td>
              <td>{{ jobStatusMap[u.job_status] || '—' }}</td>
              <td>{{ u.register_channel || '—' }}</td>
              <td class="t-xs mono">{{ u.last_login_at ? formatDate(u.last_login_at) : '—' }}</td>
              <td class="t-xs mono">{{ u.created_at ? formatDate(u.created_at) : '—' }}</td>
              <td>
                <button
                  class="btn btn-sm"
                  :class="u.status === 1 ? 'btn-danger' : 'btn-outline-brand'"
                  @click="onToggleStatus(u)"
                >
                  {{ u.status === 1 ? '封禁' : '解封' }}
                </button>
              </td>
            </tr>
            <tr v-if="!loading && !users.length">
              <td colspan="9">
                <div class="empty" style="padding:36px 16px">
                  <div class="ic">◉</div>
                  <p>暂无符合条件的用户</p>
                </div>
              </td>
            </tr>
            <tr v-if="loading">
              <td colspan="9">
                <div class="empty" style="padding:36px 16px"><p>加载中…</p></div>
              </td>
            </tr>
          </tbody>
        </table>
        <div class="pager">
          <span class="t-xs dim">共 {{ page.total }} 条 · 第 {{ page.page }} / {{ totalPages }} 页</span>
          <button class="btn btn-sm" :disabled="page.page <= 1" @click="goPage(page.page - 1)">上一页</button>
          <button class="btn btn-sm" :disabled="page.page >= totalPages" @click="goPage(page.page + 1)">下一页</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import request from '@/api/request'
import { toast } from '@/utils/ui'
import dayjs from 'dayjs'

const loading = ref(false)
const users = ref<any[]>([])
const page = reactive({ page: 1, page_size: 20, total: 0 })
const filters = reactive({ keyword: '', role: '', status: '' as string })

const totalPages = computed(() => Math.max(1, Math.ceil(page.total / page.page_size)))

const jobStatusMap: Record<string, string> = {
  student: '在校生', fresh: '应届毕业生', working: '在职', gap: '空窗期',
}

function formatDate(d: string) {
  return dayjs(d).format('YYYY-MM-DD HH:mm')
}

function onSearch() {
  page.page = 1
  loadUsers()
}

function goPage(p: number) {
  if (p < 1 || p > totalPages.value) return
  page.page = p
  loadUsers()
}

async function loadUsers() {
  loading.value = true
  try {
    const params: Record<string, any> = { page: page.page, page_size: page.page_size }
    if (filters.keyword) params.keyword = filters.keyword
    if (filters.role) params.role = filters.role
    if (filters.status) params.status = Number(filters.status)
    const r: any = await request.get('/admin/users', { params })
    users.value = r.list || []
    page.total = r.total || 0
  } catch {
    toast('用户列表加载失败')
  } finally {
    loading.value = false
  }
}

async function onToggleStatus(record: any) {
  const newStatus = record.status === 1 ? 2 : 1
  try {
    await request.put(`/admin/users/${record.id}/status`, { status: newStatus })
    toast(newStatus === 1 ? '已解封' : '已封禁')
    loadUsers()
  } catch {
    toast('操作失败，请重试')
  }
}

onMounted(loadUsers)
</script>
