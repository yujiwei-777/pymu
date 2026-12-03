import { api } from '@/api/http'

export const usersApi = {
  list(params) {
    return api.get('/admin/users', { params })
  },
  get(id) {
    return api.get(`/admin/users/${id}`)
  },
  create(data) {
    return api.post('/admin/users', data)
  },
  update(id, data) {
    return api.put(`/admin/users/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/users/${id}`)
  }
}

