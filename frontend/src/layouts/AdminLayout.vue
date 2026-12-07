<template>
  <div class="app">
    <!-- ---------- 侧边栏 ---------- -->
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">面</div>
        <div>
          <div class="brand-name">模拟面试 AI</div>
          <div class="brand-sub">运营后台</div>
        </div>
      </div>

      <nav class="nav">
        <div class="nav-group">
          <div class="nav-group-title">运营管理</div>
          <router-link
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            custom
            v-slot="{ navigate, isExactActive }"
          >
            <a class="nav-item" :class="{ active: isExactActive }" @click="navigate">
              <span class="ic">{{ item.icon }}</span>{{ item.label }}
            </a>
          </router-link>
        </div>

        <div class="nav-group">
          <div class="nav-group-title">其他</div>
          <router-link to="/home" custom v-slot="{ navigate }">
            <a class="nav-item" @click="navigate">
              <span class="ic">↩</span>返回前台
            </a>
          </router-link>
        </div>
      </nav>

      <div class="sidebar-foot">
        <div class="user-badge">
          <div class="brand-mark" style="width:28px;height:28px;font-size:13px;flex:0 0 28px">{{ avatarText }}</div>
          <div style="min-width:0">
            <div class="t-sm strong" style="line-height:1.3">{{ displayName }}</div>
            <div class="t-xs dim">运营管理员</div>
          </div>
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
          <span class="crumb">运营后台 / {{ pageTitle }}</span>
          <button class="theme-toggle" title="切换深色 / 浅色" @click="onToggleTheme">
            <span class="tt-ic">{{ isDark ? '☀' : '☾' }}</span>
            <span class="tt-tx">{{ isDark ? '浅色' : '深色' }}</span>
          </button>
          <button class="btn btn-sm" @click="onLogout">退出登录</button>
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

const navItems = [
  { to: '/admin', label: '运营概览', icon: '◫' },
  { to: '/admin/users', label: '用户管理', icon: '◉' },
  { to: '/admin/orders', label: '订单管理', icon: '▤' },
  { to: '/admin/content', label: '内容管理', icon: '▣' },
]

const pageTitle = computed(() => (route.meta.title as string) || '运营概览')

const isDark = ref(currentTheme() === 'dark')

const displayName = computed(() => userStore.user?.nickname || '管理员')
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
