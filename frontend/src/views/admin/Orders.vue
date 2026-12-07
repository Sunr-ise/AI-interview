<template>
  <div class="page-inner wide">
    <!-- ---------- 筛选 ---------- -->
    <div class="card">
      <div class="card-body">
        <div class="row wrap" style="gap:10px">
          <select class="input" style="width:160px" v-model="filters.status" @change="onSearch">
            <option value="">全部状态</option>
            <option value="1">待支付</option>
            <option value="2">已支付</option>
            <option value="3">已取消</option>
            <option value="4">已退款</option>
          </select>
          <button class="btn btn-primary btn-sm" @click="onSearch">查询</button>
        </div>
      </div>
    </div>

    <!-- ---------- 订单表 ---------- -->
    <div class="card mt16">
      <div class="card-body" style="padding:0">
        <table class="table">
          <thead>
            <tr>
              <th>订单号</th><th>用户ID</th><th>套餐ID</th><th>金额</th>
              <th>支付方式</th><th>状态</th><th>支付时间</th><th>创建时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="o in orders" :key="o.id">
              <td class="mono">{{ o.order_no }}</td>
              <td class="mono">#{{ o.user_id }}</td>
              <td class="mono">{{ o.plan_id || '—' }}</td>
              <td class="mono strong">¥{{ o.amount }}</td>
              <td>{{ channelMap[o.pay_channel] || o.pay_channel || '—' }}</td>
              <td>
                <span class="badge badge-dot" :class="statusBadge[o.status] || ''">
                  {{ statusMap[o.status] || '未知' }}
                </span>
              </td>
              <td class="t-xs mono">{{ o.paid_at ? formatDate(o.paid_at) : '—' }}</td>
              <td class="t-xs mono">{{ o.created_at ? formatDate(o.created_at) : '—' }}</td>
            </tr>
            <tr v-if="!loading && !orders.length">
              <td colspan="8">
                <div class="empty" style="padding:36px 16px">
                  <div class="ic">▤</div>
                  <p>暂无符合条件的订单</p>
                </div>
              </td>
            </tr>
            <tr v-if="loading">
              <td colspan="8">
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
const orders = ref<any[]>([])
const page = reactive({ page: 1, page_size: 20, total: 0 })
const filters = reactive({ status: '' as string })

const totalPages = computed(() => Math.max(1, Math.ceil(page.total / page.page_size)))

const statusMap: Record<number, string> = { 1: '待支付', 2: '已支付', 3: '已取消', 4: '已退款' }
const statusBadge: Record<number, string> = {
  1: 'badge-warn', 2: 'badge-ok', 3: '', 4: 'badge-danger',
}
const channelMap: Record<string, string> = { wechat: '微信支付', alipay: '支付宝', mock: '模拟支付' }

function formatDate(d: string) {
  return dayjs(d).format('YYYY-MM-DD HH:mm')
}

function onSearch() {
  page.page = 1
  loadOrders()
}

function goPage(p: number) {
  if (p < 1 || p > totalPages.value) return
  page.page = p
  loadOrders()
}

async function loadOrders() {
  loading.value = true
  try {
    const params: Record<string, any> = { page: page.page, page_size: page.page_size }
    if (filters.status) params.status = Number(filters.status)
    const r: any = await request.get('/admin/orders', { params })
    orders.value = r.list || []
    page.total = r.total || 0
  } catch {
    toast('订单列表加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadOrders)
</script>
