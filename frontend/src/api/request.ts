import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios'
import { message } from 'ant-design-vue'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 请求拦截
request.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('token')
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 二进制文件直接返回
    if (response.config.responseType === 'blob') {
      return res
    }
    // 统一响应：{ code, message, data }
    if (res && typeof res === 'object' && 'code' in res) {
      if (res.code === 0) {
        return res.data
      }
      // 业务错误
      message.error(res.message || '请求失败')
      return Promise.reject(new Error(res.message || 'Error'))
    }
    // 非标准响应（如分页直接返回）兜底
    return res
  },
  (error: AxiosError) => {
    const status = error.response?.status
    const detail: any = error.response?.data
    if (status === 401) {
      message.error(detail?.message || '登录已过期')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      router.push('/login')
    } else if (status === 402) {
      message.error(detail?.message || '额度不足，请订阅会员')
      setTimeout(() => router.push('/membership'), 1500)
    } else if (status === 403) {
      message.error(detail?.message || '无权限')
    } else if (status === 404) {
      message.error(detail?.message || '资源不存在')
    } else if (status && status >= 500) {
      message.error(detail?.message || '服务器内部错误')
    } else {
      message.error(detail?.message || error.message || '网络错误')
    }
    return Promise.reject(error)
  }
)

export default request
