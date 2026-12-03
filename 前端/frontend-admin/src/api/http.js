import axios from 'axios'
import { useAuthStore } from '@/stores/auth'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 15000
})

let pendingRefresh

api.interceptors.request.use((config) => {
  const { token } = useAuthStore()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(response => response, async (error) => {
  const { config, response } = error
  const auth = useAuthStore()
  if (response?.status !== 401 || !config || config.retried ||
      !auth.refreshToken || !config.headers.Authorization) {
    throw error
  }
  config.retried = true
  if (config.headers.Authorization === `Bearer ${auth.token}`) {
    if (!pendingRefresh) {
      const refreshToken = auth.refreshToken
      pendingRefresh = auth.refresh().catch(async (error) => {
        if (auth.refreshToken === refreshToken) await auth.logout()
        throw error
      }).finally(() => {
        pendingRefresh = null
      })
    }
    await pendingRefresh
  }
  return api(config)
})

export function buildQuery(obj = {}) {
  const params = new URLSearchParams()
  Object.entries(obj).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') params.set(k, v)
  })
  return params.toString()
}
