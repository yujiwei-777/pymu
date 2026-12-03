import { api } from '@/api/http'

export const forumApi = {
  posts(params) {
    return api.get('/admin/forum/posts', { params })
  },
  postDetail(id) {
    return api.get(`/admin/forum/posts/${id}`)
  },
  updatePost(id, data) {
    return api.put(`/admin/forum/posts/${id}`, data)
  },
  removePost(id) {
    return api.delete(`/admin/forum/posts/${id}`)
  },
  replies(postId, params) {
    // Note: replies endpoint is not under /admin in swagger
    return api.get(`/forum/posts/${postId}/replies`, { params })
  }
}

