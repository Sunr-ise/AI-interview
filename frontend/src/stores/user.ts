import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { UserOut } from '@/api/auth'

export const useUserStore = defineStore('user', () => {
  const token = ref<string>(localStorage.getItem('token') || '')
  const user = ref<UserOut | null>(
    (() => {
      const s = localStorage.getItem('user')
      try { return s ? JSON.parse(s) as UserOut : null } catch { return null }
    })()
  )

  const isLoggedIn = computed(() => !!token.value && !!user.value)
  const isVip = computed(() => !!user.value?.is_vip)
  const isAdmin = computed(() =>
    user.value?.role === 'super_admin' || user.value?.role === 'super' || user.value?.role === 'operator'
  )

  function setUser(t: string, u: UserOut) {
    token.value = t
    user.value = u
    localStorage.setItem('token', t)
    localStorage.setItem('user', JSON.stringify(u))
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('user')
  }

  function updateProfile(p: Partial<UserOut>) {
    if (user.value) {
      user.value = { ...user.value, ...p }
      localStorage.setItem('user', JSON.stringify(user.value))
    }
  }

  return { token, user, isLoggedIn, isVip, isAdmin, setUser, logout, updateProfile }
})
