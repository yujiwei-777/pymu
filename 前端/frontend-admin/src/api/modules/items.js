import { api } from '@/api/http'

export const itemsApi = {
  list(params) {
    return api.get('/admin/items', { params })
  },
  get(id) {
    return api.get(`/admin/items/${id}`)
  },
  create(data) {
    return api.post('/admin/items', data)
  },
  update(id, data) {
    return api.put(`/admin/items/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/items/${id}`)
  }
}

