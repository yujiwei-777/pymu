import { api } from '@/api/http'

export const bannersApi = {
  list() {
    return api.get('/admin/banners')
  },
  get(id) {
    return api.get(`/admin/banners/${id}`)
  },
  create(data) {
    return api.post('/admin/banners', data)
  },
  update(id, data) {
    return api.put(`/admin/banners/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/banners/${id}`)
  }
}

