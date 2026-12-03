import { defineStore } from 'pinia'
import axios from 'axios'

const authClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 15000
})

function readUser() {
  try {
    return JSON.parse(localStorage.getItem('user') || 'null')
  } catch {
    localStorage.removeItem('user')
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    refreshToken: localStorage.getItem('refresh_token') || '',
    user: readUser()
  }),
  actions: {
    async login({ username, password }) {
      const res = await authClient.post('/auth/login', {
        username,
        password
      })
      const data = res.data
      this.token = data.access_token
      this.refreshToken = data.refresh_token
      this.user = data.user
      localStorage.setItem('token', this.token)
      localStorage.setItem('refresh_token', this.refreshToken)
      localStorage.setItem('user', JSON.stringify(this.user))
      return data
    },
    async logout() {
      this.token = ''
      this.refreshToken = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')
    },
    async refresh() {
      const refreshToken = this.refreshToken
      if (!refreshToken) throw new Error('缺少续期令牌')
      const res = await authClient.post('/auth/refresh', null, {
        headers: {
          Authorization: `Bearer ${refreshToken}`
        }
      })
      const data = res.data
      if (this.refreshToken !== refreshToken) throw new Error('登录状态已变更')
      if (!data.access_token) throw new Error('续期响应缺少访问令牌')
      this.token = data.access_token
      this.refreshToken = data.refresh_token || refreshToken
      if (data.user?.id) this.user = data.user
      localStorage.setItem('token', this.token)
      if (data.refresh_token) localStorage.setItem('refresh_token', this.refreshToken)
      if (data.user?.id) localStorage.setItem('user', JSON.stringify(this.user))
      return data
    }
  }
})
