import { api, refreshSession } from './http'

export const login = (payload) => api.post('/auth/login', payload)
export const register = (payload) => api.post('/auth/register', payload)
export const logout = () => api.post('/auth/logout')
export const refresh = refreshSession
export const testToken = (method = 'get') => method === 'post' ? api.post('/auth/test') : api.get('/auth/test')

