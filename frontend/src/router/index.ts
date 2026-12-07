import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/home',
    children: [
      { path: 'home', name: 'Home', component: () => import('@/views/home/Home.vue'),
        meta: { title: '首页' } },
      { path: 'resume', name: 'Resume', component: () => import('@/views/resume/ResumeList.vue'),
        meta: { title: '我的简历', auth: true } },
      { path: 'resume/:id', name: 'ResumeDetail', component: () => import('@/views/resume/ResumeDetail.vue'),
        meta: { title: '简历详情', auth: true } },
      { path: 'setup', name: 'Setup', component: () => import('@/views/setup/Setup.vue'),
        meta: { title: '面试配置', auth: true } },
      { path: 'interview/:id', name: 'Interview', component: () => import('@/views/interview/Interview.vue'),
        meta: { title: '面试中', auth: true, layout: 'blank' } },
      { path: 'report', name: 'ReportList', component: () => import('@/views/report/ReportList.vue'),
        meta: { title: '我的报告', auth: true } },
      { path: 'report/:id', name: 'ReportDetail', component: () => import('@/views/report/ReportDetail.vue'),
        meta: { title: '评估报告', auth: true } },
      { path: 'growth', name: 'Growth', component: () => import('@/views/growth/Growth.vue'),
        meta: { title: '成长档案', auth: true } },
      { path: 'content', name: 'Content', component: () => import('@/views/content/Content.vue'),
        meta: { title: '内容中心' } },
      { path: 'membership', name: 'Membership', component: () => import('@/views/membership/Membership.vue'),
        meta: { title: '会员中心', auth: true } },
      { path: 'settings', name: 'Settings', component: () => import('@/views/settings/Settings.vue'),
        meta: { title: '设置', auth: true } },
    ],
  },
  { path: '/login', name: 'Login', component: () => import('@/views/auth/Login.vue'),
    meta: { title: '登录' } },
  { path: '/register', name: 'Register', component: () => import('@/views/auth/Login.vue'),
    meta: { title: '注册' } },
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { auth: true, role: 'admin' },
    children: [
      { path: '', name: 'AdminHome', component: () => import('@/views/admin/Overview.vue'),
        meta: { title: '管理后台' } },
      { path: 'users', name: 'AdminUsers', component: () => import('@/views/admin/Users.vue'),
        meta: { title: '用户管理' } },
      { path: 'orders', name: 'AdminOrders', component: () => import('@/views/admin/Orders.vue'),
        meta: { title: '订单管理' } },
      { path: 'content', name: 'AdminContent', component: () => import('@/views/admin/Content.vue'),
        meta: { title: '内容管理' } },
    ],
  },
  { path: '/share/:token', name: 'Share', component: () => import('@/views/report/ReportDetail.vue'),
    meta: { title: '分享报告' } },
  { path: '/:pathMatch(.*)*', redirect: '/home' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()
  document.title = `${to.meta.title || ''} - AI 模拟面试助手`

  if (to.meta.auth) {
    if (!userStore.isLoggedIn) {
      // 尝试从 localStorage 恢复
      const token = localStorage.getItem('token')
      const userStr = localStorage.getItem('user')
      if (token && userStr) {
        try {
          userStore.token = token
          userStore.user = JSON.parse(userStr)
        } catch {
          return next({ name: 'Login', query: { redirect: to.fullPath } })
        }
      } else {
        return next({ name: 'Login', query: { redirect: to.fullPath } })
      }
    }
    // 管理员路由校验
    if (to.meta.role === 'admin' && !userStore.isAdmin) {
      return next({ name: 'Login' })
    }
  }
  next()
})

export default router
