import axios from 'axios'

const baseURL = (import.meta.env.VITE_API_BASE || '/api').replace(/\/$/, '')
import { api } from '@/api/http'

const BASE = ''

export const authApi = {
  login(payload) {
    return axios.post(`${baseURL}/auth/login`, payload)
  },
  logout() {
    return api.post(`${BASE}/auth/logout`)
  },
  refreshWithRefreshToken(refreshToken) {
    return axios.post(`${baseURL}/auth/refresh`, null, {
      headers: { Authorization: `Bearer ${refreshToken}` }
    })
  }
}

