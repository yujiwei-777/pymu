import { api } from '@/api/http'

export const configsApi = {
  list() {
    return api.get('/admin/system/configs')
  },
  get(id) {
    return api.get(`/admin/system/configs/${id}`)
  },
  create(data) {
    return api.post('/admin/system/configs', data)
  },
  update(id, data) {
    return api.put(`/admin/system/configs/${id}`, data)
  },
  remove(id) {
    return api.delete(`/admin/system/configs/${id}`)
  }
}

