<template>
  <div class="login-wrap">
    <div class="login-left">
      <div class="l-brand">
        <div class="brand-mark">面</div>
        <span>模拟面试 AI 助手</span>
      </div>
      <h1>把每一次练习<br>变成一次真实的进步</h1>
      <p class="l-desc">上传简历、选定目标岗位，与 AI 面试官进行一场完整的语音模拟面试，结束后拿到一份带证据的评估报告。</p>
      <div class="l-list">
        <div class="l-item"><div class="l-item-n">1</div><div><b>简历 × 岗位驱动</b><span>题目来自你自己的经历与目标 JD，而非通用题库</span></div></div>
        <div class="l-item"><div class="l-item-n">2</div><div><b>真语音、会追问</b><span>开口作答，AI 会像真人一样对含糊的回答继续追问</span></div></div>
        <div class="l-item"><div class="l-item-n">3</div><div><b>每条评价都有证据</b><span>扣分处引用你的原话或录音时间点，不做主观判断</span></div></div>
        <div class="l-item"><div class="l-item-n">4</div><div><b>看得见的成长</b><span>六维能力随场次变化，薄弱点自动识别</span></div></div>
      </div>
      <div class="l-foot">© 2026 模拟面试 AI 助手 · 数据全程加密，可随时删除</div>
    </div>

    <div class="login-right login-right-pos">
      <button class="login-theme" title="切换深色 / 浅色" @click="onToggleTheme">
        <span>{{ isDark ? '☀' : '☾' }}</span> <span>{{ isDark ? '浅色' : '深色' }}</span>
      </button>
      <div class="login-form">
        <h2>欢迎回来</h2>
        <p class="t-sm muted mb16">登录后继续你的面试练习</p>

        <div class="login-tabs">
          <button class="login-tab" :class="{ active: tab === 'phone' }" @click="tab = 'phone'">手机验证码</button>
          <button class="login-tab" :class="{ active: tab === 'password' }" @click="tab = 'password'">账号密码</button>
        </div>

        <!-- 手机验证码（注册 / 登录） -->
        <div v-if="tab === 'phone'">
          <div class="field">
            <label>手机号</label>
            <div class="phone-input">
              <input class="input" value="+86" style="width:66px;flex:0 0 66px;text-align:center" readonly>
              <input class="input" v-model="reg.phone" placeholder="请输入手机号" maxlength="11">
            </div>
          </div>
          <div class="field">
            <label>验证码</label>
            <div class="code-input">
              <input class="input" v-model="reg.code" placeholder="6 位验证码（开发模式 1234）">
              <button class="btn" style="flex:0 0 108px" :disabled="countdown > 0" @click="onSendCode">
                {{ countdown > 0 ? `${countdown}s 后重发` : '获取验证码' }}
              </button>
            </div>
          </div>
          <div class="field">
            <label>设置密码</label>
            <input class="input" v-model="reg.password" type="password" placeholder="设置登录密码（至少 6 位）">
          </div>
          <div class="field">
            <label>昵称（选填）</label>
            <input class="input" v-model="reg.nickname" placeholder="如何称呼你">
          </div>
          <label class="checkbox mb12">
            <input type="checkbox" v-model="reg.consent">
            <span>我已阅读并同意《用户协议》《隐私政策》，并同意产品处理我的简历与录音数据</span>
          </label>
          <button class="btn btn-primary btn-lg btn-block" :disabled="loading" @click="onRegister">
            {{ loading ? '处理中…' : '登录 / 注册' }}
          </button>
          <div class="t-xs muted mt12" style="line-height:1.6">首次输入手机号将自动注册；开发模式验证码固定为 <b>1234</b></div>
        </div>

        <!-- 账号密码 -->
        <div v-else>
          <div class="seg" style="display:flex;margin-bottom:14px;width:100%">
            <button :class="{ active: loginKind === 'user' }" style="flex:1" @click="loginKind = 'user'">用户登录</button>
            <button :class="{ active: loginKind === 'admin' }" style="flex:1" @click="loginKind = 'admin'">管理员</button>
          </div>
          <div class="field">
            <label>{{ loginKind === 'admin' ? '管理员账号' : '手机号' }}</label>
            <input class="input" v-model="loginForm.account" :placeholder="loginKind === 'admin' ? '请输入管理员账号' : '请输入手机号'">
          </div>
          <div class="field">
            <label>密码</label>
            <input class="input" v-model="loginForm.password" type="password" placeholder="请输入密码" @keyup.enter="onLogin">
          </div>
          <button class="btn btn-primary btn-lg btn-block" :disabled="loading" @click="onLogin">
            {{ loading ? '登录中…' : '登录' }}
          </button>
          <div class="t-xs muted mt12" style="line-height:1.6">
            <span v-if="loginKind === 'admin'">默认管理员：admin / admin123</span>
            <span v-else>未注册过的手机号请先使用「手机验证码」注册</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { login, adminLogin, register, sendSms } from '@/api/auth'
import { toast, toggleTheme, currentTheme } from '@/utils/ui'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const tab = ref<'phone' | 'password'>('password')
const loginKind = ref<'user' | 'admin'>('user')
const loading = ref(false)
const countdown = ref(0)
const isDark = ref(currentTheme() === 'dark')

const reg = reactive({ phone: '', code: '', password: '', nickname: '', consent: true })
const loginForm = reactive({ account: '', password: '' })

function onToggleTheme() {
  toggleTheme()
  isDark.value = currentTheme() === 'dark'
}

async function onSendCode() {
  if (!/^1\d{10}$/.test(reg.phone)) {
    toast('请输入正确的手机号')
    return
  }
  try {
    await sendSms({ phone: reg.phone, biz_type: 'register' })
    toast('验证码已发送（开发模式：1234）')
    countdown.value = 60
    const timer = setInterval(() => {
      countdown.value--
      if (countdown.value <= 0) clearInterval(timer)
    }, 1000)
  } catch {
    toast('验证码发送失败，请稍后重试')
  }
}

async function onRegister() {
  if (!/^1\d{10}$/.test(reg.phone)) return toast('请输入正确的手机号')
  if (!reg.code) return toast('请输入验证码')
  if (reg.password.length < 6) return toast('密码至少 6 位')
  if (!reg.consent) return toast('请先同意用户协议与隐私政策')
  loading.value = true
  try {
    const r: any = await register({
      phone: reg.phone,
      code: reg.code,
      password: reg.password,
      nickname: reg.nickname || undefined,
      consent_recording: true,
      consent_resume_process: true,
    })
    userStore.setUser(r.token, r.user)
    toast('登录成功')
    router.push((route.query.redirect as string) || '/home')
  } catch {
    toast('注册失败，请检查验证码或该手机号已注册')
  } finally {
    loading.value = false
  }
}

async function onLogin() {
  if (!loginForm.account || !loginForm.password) return toast('请输入账号与密码')
  loading.value = true
  try {
    if (loginKind.value === 'admin') {
      const r: any = await adminLogin({ username: loginForm.account, password: loginForm.password })
      // 管理员接口返回 token + 管理员信息（无 user 字段），构造前端用户对象
      userStore.setUser(r.token, {
        id: r.admin_id,
        nickname: r.real_name || r.username,
        avatar_url: '',
        role: r.role === 'super' ? 'super_admin' : (r.role || 'operator'),
        is_vip: false,
      })
      toast('管理员登录成功')
      router.push((route.query.redirect as string) || '/admin')
    } else {
      const r: any = await login({ phone: loginForm.account, password: loginForm.password })
      userStore.setUser(r.token, r.user)
      toast('登录成功')
      router.push((route.query.redirect as string) || '/home')
    }
  } catch {
    toast('登录失败，账号或密码错误')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-right-pos { position: relative; }
</style>
