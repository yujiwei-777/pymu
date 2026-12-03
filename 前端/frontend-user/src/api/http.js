import axios from 'axios'
import { useUserStore } from '../store/user'

const API_BASE = import.meta.env.VITE_API_BASE || '/api'
const refreshClient = axios.create({ baseURL: API_BASE, timeout: 15000 })
export const api = axios.create({ baseURL: API_BASE, timeout: 15000 })

let pendingRefresh

export async function refreshSession() {
  if (!pendingRefresh) {
    const user = useUserStore()
    const refreshToken = user.refreshToken
    if (!refreshToken) throw new Error('缺少续期令牌')

    pendingRefresh = refreshClient.post('/auth/refresh', null, {
      headers: { Authorization: `Bearer ${refreshToken}` }
    }).then((response) => {
      if (user.refreshToken !== refreshToken) throw new Error('登录状态已变更')
      const { access_token, refresh_token, user: profile } = response.data
      if (!access_token) throw new Error('续期响应缺少访问令牌')
      user.setTokens(access_token, refresh_token || refreshToken)
      if (profile?.id) user.setProfile(profile)
      return response
    }).catch((error) => {
      if (user.refreshToken === refreshToken) user.logout()
      throw error
    }).finally(() => {
      pendingRefresh = null
    })
  }
  return pendingRefresh
}

api.interceptors.request.use((config) => {
  const { accessToken } = useUserStore()
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  return config
})

api.interceptors.response.use(response => response, async (error) => {
  const { config, response } = error
  const user = useUserStore()
  if (response?.status !== 401 || !config || config.retried ||
      !config.headers.Authorization || /^\/auth\/(login|register|logout|refresh)$/.test(config.url)) {
    throw error
  }
  config.retried = true
  if (config.headers.Authorization === `Bearer ${user.accessToken}`) {
    await refreshSession()
  } else if (!user.accessToken) {
    throw error
  }
  return api(config)
})

export function assetUrl(path) {
  if (!path || /^https?:\/\//i.test(path)) return path || ''
  const base = (import.meta.env.VITE_ASSET_BASE || '').replace(/\/$/, '')
  return `${base}/${path.replace(/^\/+/, '')}`
}
