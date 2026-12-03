import { api } from '@/api/http'

export const commentsApi = {
  list(params) {
    return api.get('/admin/comments', { params })
  },
  get(id) {
    return api.get(`/admin/comments/${id}`)
  },
  update(id, data) {
    return api.put(`/admin/comments/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/comments/${id}`)
  }
}

