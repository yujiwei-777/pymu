import { api } from '@/api/http'

export const categoriesApi = {
  list(params) {
    return api.get('/admin/categories', { params })
  },
  get(id) {
    return api.get(`/admin/categories/${id}`)
  },
  create(data) {
    return api.post('/admin/categories', data)
  },
  update(id, data) {
    return api.put(`/admin/categories/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/categories/${id}`)
  }
}

