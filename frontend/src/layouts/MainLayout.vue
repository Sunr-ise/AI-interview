<template>
  <!-- 面试间等全屏页面：不套应用框架 -->
  <router-view v-if="isBlank" />

  <div class="app" v-else>
    <!-- ---------- 侧边栏 ---------- -->
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">面</div>
        <div>
          <div class="brand-name">模拟面试 AI</div>
          <div class="brand-sub">Interview Copilot</div>
        </div>
      </div>

      <nav class="nav">
        <div class="nav-group">
          <div class="nav-group-title">练习</div>
          <router-link class="nav-item" to="/home"><span class="ic">◱</span>工作台</router-link>
          <router-link class="nav-item" to="/resume"><span class="ic">▤</span>简历管理</router-link>
          <router-link class="nav-item" to="/setup"><span class="ic">◎</span>发起面试</router-link>
        </div>

        <div class="nav-group">
          <div class="nav-group-title">结果</div>
          <router-link class="nav-item" to="/report"><span class="ic">▦</span>评估报告</router-link>
          <router-link class="nav-item" to="/growth"><span class="ic">◔</span>成长档案</router-link>
        </div>

        <div class="nav-group">
          <div class="nav-group-title">内容与账户</div>
          <router-link class="nav-item" to="/content"><span class="ic">▣</span>内容中心</router-link>
          <router-link class="nav-item" to="/membership"><span class="ic">◈</span>会员中心</router-link>
          <router-link class="nav-item" to="/settings"><span class="ic">⚙</span>设置与隐私</router-link>
        </div>

        <div class="nav-group" v-if="userStore.isAdmin">
          <div class="nav-group-title">运营</div>
          <router-link class="nav-item" to="/admin"><span class="ic">◫</span>运营后台</router-link>
        </div>
      </nav>

      <div class="sidebar-foot">
        <div class="quota-box">
          <div class="q-title">
            <span>本月面试额度</span>
            <span>{{ userStore.isVip ? '会员版' : '免费版' }}</span>
          </div>
          <div class="q-num">
            {{ userStore.isVip ? '不限' : '—' }}<small v-if="!userStore.isVip"> / 3 次</small>
          </div>
          <div class="bar" style="margin-top:8px"><i :style="{ width: userStore.isVip ? '100%' : '33%' }"></i></div>
          <button v-if="!userStore.isVip" class="btn btn-sm btn-block" style="margin-top:10px" @click="$router.push('/membership')">
            升级会员解锁不限次
          </button>
          <div v-else class="t-xs muted" style="margin-top:8px;text-align:center">会员权益生效中</div>
        </div>

        <div class="user-badge">
          <div class="brand-mark" style="width:28px;height:28px;font-size:13px;flex:0 0 28px">{{ avatarText }}</div>
          <div style="min-width:0">
            <div class="t-sm strong" style="line-height:1.3">{{ displayName }}</div>
            <div class="t-xs dim">{{ userStore.isVip ? '会员用户' : '免费用户' }}</div>
          </div>
          <button class="btn btn-sm" @click="onLogout">退出</button>
        </div>
      </div>
    </aside>

    <!-- ---------- 主区 ---------- -->
    <div class="main">
      <div class="topbar">
        <div>
          <h2>{{ pageTitle }}</h2>
        </div>
        <div class="topbar-right">
          <span class="crumb">首页 / {{ pageTitle }}</span>
          <span class="badge badge-ok badge-dot">服务正常</span>
          <button class="theme-toggle" title="切换深色 / 浅色" @click="onToggleTheme">
            <span class="tt-ic">{{ isDark ? '☀' : '☾' }}</span>
            <span class="tt-tx">{{ isDark ? '浅色' : '深色' }}</span>
          </button>
          <div class="row" style="gap:6px">
            <div class="brand-mark" style="width:26px;height:26px;font-size:13px">{{ avatarText }}</div>
            <span class="t-sm strong">{{ displayName }}</span>
          </div>
        </div>
      </div>

      <main class="page">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { toggleTheme, currentTheme } from '@/utils/ui'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isBlank = computed(() => route.meta.layout === 'blank')
const pageTitle = computed(() => (route.meta.title as string) || '工作台')

const isDark = ref(currentTheme() === 'dark')

const displayName = computed(() => userStore.user?.nickname || '学习者')
const avatarText = computed(() => displayName.value.slice(0, 1))

function onToggleTheme() {
  toggleTheme()
  isDark.value = currentTheme() === 'dark'
}

function onLogout() {
  userStore.logout()
  router.push('/login')
}
</script>
