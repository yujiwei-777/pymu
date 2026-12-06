import { api } from './http'

export const getPosts = (params) => api.get('/forum/posts', { params })
export const createPost = (payload) => api.post('/forum/posts', payload) // { title, content }
export const getPostDetail = (id, { signal } = {}) => api.get(`/forum/posts/${id}`, { signal })
export const updatePost = (id, payload) => api.put(`/forum/posts/${id}`, payload)
export const deletePost = (id) => api.delete(`/forum/posts/${id}`)
export const likePost = (id) => api.post(`/forum/posts/${id}/like`)
export const unlikePost = (id) => api.delete(`/forum/posts/${id}/like`)
export const getPostReplies = (id, params, { signal } = {}) => api.get(`/forum/posts/${id}/replies`, { params, signal })
export const replyToPost = (id, payload) => api.post(`/forum/posts/${id}/replies`, payload) // { content, reply_to_id? }
export const likeReply = (reply_id) => api.post(`/forum/replies/${reply_id}/like`)
export const getMyPosts = (params) => api.get('/forum/my-posts', { params })

