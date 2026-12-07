<template>
  <div class="page-inner">
    <!-- ---------- 当前状态 ---------- -->
    <div class="card">
      <div class="card-body">
        <div class="row-between" style="flex-wrap:wrap;gap:16px">
          <div>
            <div class="t-xs dim">当前状态</div>
            <template v-if="userStore.isVip">
              <div style="font-size:17px;font-weight:650;margin-top:2px">
                会员版 · 全部权益生效中
              </div>
              <div class="t-sm muted mt8">
                会员有效期至 {{ formatDate(vipExpireAt) }}
              </div>
            </template>
            <template v-else>
              <div style="font-size:17px;font-weight:650;margin-top:2px">
                免费版 · 剩余 {{ quota.remaining ?? 0 }} 次面试额度
              </div>
              <div class="t-sm muted mt8">
                注册赠送 {{ quota.free_total ?? 3 }} 次免费额度，升级会员解锁不限次面试
              </div>
            </template>
          </div>
          <div class="row" style="gap:20px">
            <div style="text-align:right">
              <div class="t-xs dim">本月已用</div>
              <div style="font-size:20px;font-weight:650" class="mono">
                <template v-if="userStore.isVip">不限</template>
                <template v-else>{{ quota.free_used ?? 0 }} / {{ quota.free_total ?? 3 }}</template>
              </div>
            </div>
            <div style="text-align:right">
              <div class="t-xs dim">简历份数</div>
              <div style="font-size:20px;font-weight:650" class="mono">
                {{ userStore.isVip ? '不限' : '2 份' }}
              </div>
            </div>
            <button v-if="!userStore.isVip" class="btn btn-primary btn-lg" @click="scrollToPlans">升级会员</button>
            <span v-else class="badge badge-ok badge-dot" style="height:28px;padding:0 12px">会员生效中</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ---------- 套餐 ---------- -->
    <div ref="plansRef" class="grid g3 mt16">
      <div
        v-for="p in plans"
        :key="p.id"
        class="plan-card"
        :class="{ featured: isFeatured(p), selected: selectedPlanId === p.id }"
        @click="selectedPlanId = p.id"
      >
        <div v-if="isFeatured(p)" class="pc-tag">{{ p.discount_note || '最划算' }}</div>
        <div class="pc-name">{{ p.plan_name }}</div>
        <div class="pc-price">¥{{ p.price }}<small> / {{ durationLabel(p.duration_days) }}</small></div>
        <div v-if="p.origin_price" class="pc-origin">原价 ¥{{ p.origin_price }}</div>
        <ul class="pc-list">
          <li v-for="(f, i) in planFeatures(p)" :key="i"><span class="k">✓</span>{{ f }}</li>
        </ul>
        <button
          class="btn mt16 btn-block"
          :class="isFeatured(p) ? 'btn-primary' : ''"
          :disabled="userStore.isVip"
          @click.stop="onSelectPlan(p)"
        >
          {{ userStore.isVip ? '当前为会员' : `选择${p.plan_name}` }}
        </button>
      </div>
    </div>

    <!-- ---------- 权益对比 ---------- -->
    <div class="card mt16">
      <div class="card-head"><h3>权益对比</h3></div>
      <div class="card-body" style="padding:0">
        <table class="table">
          <thead><tr><th>权益项</th><th>免费用户</th><th>会员</th></tr></thead>
          <tbody>
            <tr v-for="b in benefits" :key="b.name">
              <td class="strong">{{ b.name }}</td>
              <td>{{ b.free }}</td>
              <td style="color:var(--ok-600)">{{ b.vip }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ---------- 订单记录 ---------- -->
    <div class="card mt16">
      <div class="card-head">
        <h3>订单记录</h3>
        <span class="sub">共 {{ orders.length }} 条</span>
      </div>
      <div class="card-body" style="padding:0">
        <table class="table" v-if="orders.length">
          <thead><tr><th>订单号</th><th>商品</th><th>金额</th><th>支付方式</th><th>下单时间</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="o in orders" :key="o.id">
              <td class="mono">{{ o.order_no }}</td>
              <td>{{ orderProduct(o) }}</td>
              <td class="mono">¥{{ o.pay_amount ?? o.amount ?? 0 }}</td>
              <td>{{ channelLabel(o.pay_channel) }}</td>
              <td class="mono">{{ o.created_at ? formatDate(o.created_at) : '—' }}</td>
              <td><span class="badge" :class="orderStatusBadge[o.status] || ''">{{ orderStatusMap[o.status] || '未知' }}</span></td>
            </tr>
          </tbody>
        </table>
        <div v-else class="empty">
          <div class="ic">▤</div>
          <p>{{ loadingOrders ? '加载中…' : '暂无订单记录' }}</p>
        </div>
      </div>
    </div>

    <!-- ---------- 支付确认弹窗 ---------- -->
    <div v-if="payVisible" class="modal-mask show" @click.self="payVisible = false">
      <div class="modal">
        <div class="modal-head">
          <h3>确认订单</h3>
        </div>
        <div class="modal-body">
          <template v-if="selectedPlan">
            <div class="row-between" style="padding:6px 0">
              <span class="muted">套餐</span>
              <span class="strong">{{ selectedPlan.plan_name }}</span>
            </div>
            <div class="row-between" style="padding:6px 0">
              <span class="muted">时长</span>
              <span>{{ durationLabel(selectedPlan.duration_days) }}</span>
            </div>
            <div class="row-between" style="padding:6px 0">
              <span class="muted">金额</span>
              <span style="font-size:18px;font-weight:700;color:var(--danger-600)" class="mono">¥{{ selectedPlan.price }}</span>
            </div>
            <div class="sep"></div>
            <div class="t-sm strong mb8">支付方式</div>
            <div class="seg">
              <button :class="{ active: payChannel === 'wechat' }" @click="payChannel = 'wechat'">微信支付</button>
              <button :class="{ active: payChannel === 'alipay' }" @click="payChannel = 'alipay'">支付宝</button>
            </div>
            <div class="notice mt16">
              <span class="ic">ⓘ</span>
              <div>演示环境：确认后将模拟支付成功并开通会员权益。</div>
            </div>
          </template>
        </div>
        <div class="modal-foot">
          <button class="btn" :disabled="paying" @click="payVisible = false">取消</button>
          <button class="btn btn-primary" :disabled="paying" @click="onPay">
            {{ paying ? '支付中…' : '确认支付' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { toast } from '@/utils/ui'
import {
  listPlans, createOrder, payCallback, listOrders, getSubscription,
  type Plan, type Order, type Subscription,
} from '@/api/membership'
import { getQuota } from '@/api/user'
import dayjs from 'dayjs'

const userStore = useUserStore()

const plans = ref<Plan[]>([])
const orders = ref<Order[]>([])
const subscription = ref<Subscription>({})
const quota = ref<any>({ remaining: 0, free_total: 3, free_used: 0, is_vip: false })
const loadingOrders = ref(false)

const selectedPlanId = ref<number>()
const payVisible = ref(false)
const paying = ref(false)
const payChannel = ref('wechat')
const plansRef = ref<HTMLElement>()

const selectedPlan = computed(() => plans.value.find(p => p.id === selectedPlanId.value))

const vipExpireAt = computed(
  () => subscription.value.expire_at || userStore.user?.vip_expire_at || ''
)

const benefits = [
  { name: '完整面试次数', free: '3 次（注册赠送）', vip: '不限' },
  { name: '简历份数', free: '2 份', vip: '不限' },
  { name: '简历诊断', free: '简版（Top 3 问题）', vip: '完整版（逐段改写 + 缺口分析）' },
  { name: '面试官人设', free: '2 种', vip: '全部 4 种' },
  { name: '播报音色', free: '2 款', vip: '全部 4 款' },
  { name: '成长档案', free: '近 5 场', vip: '全量 + 场次对比' },
  { name: '报告导出 PDF', free: '✗', vip: '✓' },
  { name: '逐题录音回放', free: '✓', vip: '✓' },
]

const orderStatusMap: Record<number, string> = { 1: '待支付', 2: '已完成', 3: '已取消', 4: '已退款' }
const orderStatusBadge: Record<number, string> = {
  1: 'badge-warn', 2: 'badge-ok', 3: '', 4: 'badge-danger',
}

function formatDate(d?: string) {
  return d ? dayjs(d).format('YYYY-MM-DD HH:mm') : '—'
}

function durationLabel(days?: number) {
  if (!days) return '—'
  if (days >= 365) return '年'
  if (days >= 90) return '季'
  if (days >= 30) return '月'
  return `${days} 天`
}

function isFeatured(p: Plan) {
  // 时长最长的套餐为推荐套餐（年卡）
  const maxDays = Math.max(...plans.value.map(x => x.duration_days || 0))
  return (p.duration_days || 0) === maxDays && maxDays > 0
}

function planFeatures(p: Plan): string[] {
  if ((p.duration_days || 0) >= 365) {
    return [
      '月卡全部权益',
      `折合每月仅 ¥${((p.price || 0) / 12).toFixed(1)}`,
      '优先体验新功能',
      '专属客服答疑',
      '可开具发票',
    ]
  }
  return [
    '不限次模拟面试',
    '不限份简历与完整诊断',
    '全部面试官人设与音色',
    '全量成长档案与趋势',
    'PDF 报告导出',
  ]
}

function orderProduct(o: Order) {
  const plan = plans.value.find(p => p.id === o.plan_id)
  if (plan) return plan.plan_name
  if (o.order_type === 'trial') return '体验包 · 免费额度'
  return '会员套餐'
}

function channelLabel(ch?: string) {
  if (ch === 'wechat') return '微信支付'
  if (ch === 'alipay') return '支付宝'
  return '—'
}

function scrollToPlans() {
  plansRef.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function onSelectPlan(p: Plan) {
  if (userStore.isVip) return
  selectedPlanId.value = p.id
  payVisible.value = true
}

async function onPay() {
  if (!selectedPlanId.value) return
  paying.value = true
  try {
    const order: any = await createOrder(selectedPlanId.value, payChannel.value)
    await payCallback(order.order_no, payChannel.value)
    toast('支付成功，会员已生效')
    payVisible.value = false
    await loadData()
    await loadOrders()
  } catch {
    toast('演示环境：支付流程待接入')
  } finally {
    paying.value = false
  }
}

async function loadData() {
  try {
    const [ps, q, s] = await Promise.all([listPlans(), getQuota(), getSubscription()])
    plans.value = (ps as any) || []
    quota.value = q || quota.value
    subscription.value = (s as any) || {}
    // 按时长升序（月 → 季 → 年），再把最长套餐（年卡·最划算）移到中间位
    plans.value.sort((a, b) => (a.duration_days || 0) - (b.duration_days || 0))
    if (plans.value.length >= 3) {
      const yearly = plans.value.splice(plans.value.length - 1, 1)[0]
      plans.value.splice(1, 0, yearly)
    }
  } catch {
    toast('套餐信息加载失败，请稍后重试')
  }
}

async function loadOrders() {
  loadingOrders.value = true
  try {
    orders.value = ((await listOrders()) as any) || []
  } catch {
    orders.value = []
  } finally {
    loadingOrders.value = false
  }
}

onMounted(() => {
  loadData()
  loadOrders()
})
</script>

<style scoped>
.plan-card.selected {
  border-color: var(--brand-600);
  box-shadow: 0 6px 20px rgba(26, 86, 219, .13);
}
</style>
