<template>
  <div class="page-inner wide">
    <!-- ---------- KPI ---------- -->
    <div class="grid g4">
      <div class="card kpi" v-for="k in kpis" :key="k.label">
        <div class="k-label">{{ k.label }}</div>
        <div class="k-value">{{ k.value }}<small v-if="k.suffix"> {{ k.suffix }}</small></div>
        <div class="k-delta dim">{{ k.hint }}</div>
      </div>
    </div>

    <!-- ---------- 趋势 / 漏斗 ---------- -->
    <div class="grid g-side mt16">
      <div class="card">
        <div class="card-head"><h3>近 14 天面试场次</h3></div>
        <div class="card-body">
          <div class="empty" style="padding:48px 20px">
            <div class="ic">◱</div>
            <p>趋势统计即将上线，数据积累后自动展示</p>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>会员转化漏斗</h3></div>
        <div class="card-body">
          <div class="t-xs muted" style="margin-bottom:14px">产品运营数据 · 随使用自动追踪</div>
          <div v-for="f in funnel" :key="f.label" style="margin-bottom:14px">
            <div class="row-between t-sm">
              <span>{{ f.label }}</span>
              <span class="mono strong">{{ f.value }}</span>
            </div>
            <div class="bar mt8"><i :style="{ width: f.width }"></i></div>
          </div>
        </div>
      </div>
    </div>

    <!-- ---------- 最近订单 / 抽检 ---------- -->
    <div class="grid g2 mt16">
      <div class="card">
        <div class="card-head">
          <h3>最近订单</h3>
          <div class="right"><button class="btn btn-sm" @click="$router.push('/admin/orders')">全部订单</button></div>
        </div>
        <div class="card-body" style="padding:0">
          <table v-if="recentOrders.length" class="table">
            <thead><tr><th>订单号</th><th>用户</th><th>金额</th><th>状态</th></tr></thead>
            <tbody>
              <tr v-for="o in recentOrders" :key="o.id">
                <td class="mono">{{ o.order_no }}</td>
                <td class="mono">#{{ o.user_id }}</td>
                <td class="mono">¥{{ o.amount }}</td>
                <td><span class="badge" :class="orderStatusBadge[o.status] || ''">{{ orderStatusMap[o.status] || '未知' }}</span></td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty" style="padding:36px 16px">
            <div class="ic">▤</div>
            <p>{{ loading ? '加载中…' : '暂无订单' }}</p>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>报告质量抽检</h3><span class="sub">用于提示词迭代</span></div>
        <div class="card-body" style="padding:0">
          <table class="table">
            <thead><tr><th>报告编号</th><th>岗位</th><th>评分一致性</th><th>证据完整度</th><th></th></tr></thead>
            <tbody>
              <tr><td colspan="5">
                <div class="empty" style="padding:36px 16px">
                  <div class="ic">◈</div>
                  <p>暂无抽检记录</p>
                </div>
              </td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import request from '@/api/request'

const loading = ref(false)
const stats = ref<any>({})
const recentOrders = ref<any[]>([])

const orderStatusMap: Record<number, string> = { 1: '待支付', 2: '已支付', 3: '已取消', 4: '已退款' }
const orderStatusBadge: Record<number, string> = {
  1: 'badge-warn', 2: 'badge-ok', 3: '', 4: 'badge-danger',
}

const kpis = computed(() => [
  { label: '总用户数', value: stats.value.user_count ?? '—', suffix: '人', hint: '累计注册用户' },
  { label: '面试场次', value: stats.value.session_count ?? '—', suffix: '场', hint: '累计模拟面试' },
  { label: '报告数', value: stats.value.report_count ?? '—', suffix: '份', hint: '累计评估报告' },
  { label: '已支付金额', value: stats.value.paid_amount ?? '—', suffix: '元', hint: `订单 ${stats.value.order_count ?? 0} 单` },
])

const funnel = computed(() => {
  const users = stats.value.user_count || 0
  const sessions = stats.value.session_count || 0
  const orders = stats.value.order_count || 0
  const w = (v: number) => (users ? `${Math.max(4, Math.round((v / users) * 100))}%` : '4%')
  return [
    { label: '注册用户', value: users || '—', width: '100%' },
    { label: '完成 1 场面试', value: sessions || '—', width: w(sessions) },
    { label: '产生订单', value: orders || '—', width: w(orders) },
    { label: '已支付', value: stats.value.paid_amount ? `${orders} 单` : '—', width: w(orders) },
  ]
})

onMounted(async () => {
  loading.value = true
  try {
    const [s, o] = await Promise.allSettled([
      request.get('/admin/stats/overview'),
      request.get('/admin/orders', { params: { page: 1, page_size: 5 } }),
    ])
    if (s.status === 'fulfilled') stats.value = (s.value as any) || {}
    if (o.status === 'fulfilled') recentOrders.value = (o.value as any)?.list || []
  } finally {
    loading.value = false
  }
})
</script>
