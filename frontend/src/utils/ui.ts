// 原型风格的轻量 UI 工具：toast 与主题切换（与设计系统 styles.css 配套）

let toastEl: HTMLElement | null = null
let toastTimer: ReturnType<typeof setTimeout> | null = null

export function toast(msg: string, duration = 2200) {
  if (!toastEl) {
    toastEl = document.createElement('div')
    toastEl.className = 'toast'
    document.body.appendChild(toastEl)
  }
  toastEl.textContent = msg
  // 强制重绘后再加 show，保证过渡生效
  void toastEl.offsetWidth
  toastEl.classList.add('show')
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toastEl?.classList.remove('show')
  }, duration)
}

const THEME_KEY = 'ai-interview-theme'

export function initTheme() {
  const saved = localStorage.getItem(THEME_KEY)
  applyTheme(saved === 'dark' ? 'dark' : 'light')
}

export function applyTheme(theme: 'light' | 'dark') {
  document.documentElement.setAttribute('data-theme', theme)
  localStorage.setItem(THEME_KEY, theme)
}

export function toggleTheme(): 'light' | 'dark' {
  const cur = document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'
  const next = cur === 'dark' ? 'light' : 'dark'
  document.documentElement.classList.add('theme-anim')
  applyTheme(next)
  setTimeout(() => document.documentElement.classList.remove('theme-anim'), 220)
  return next
}

export function currentTheme(): 'light' | 'dark' {
  return document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'
}
