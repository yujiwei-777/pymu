import { api } from './http'

export const getProfile = () => api.get('/user/profile')
export const updateProfile = (payload) => api.put('/user/profile', payload) // UpdateProfile
export const changePassword = (payload) => api.put('/user/password', payload)
export const getCollections = () => api.get('/user/collections')
export const getUserComments = () => api.get('/user/comments')
export const getUserPosts = () => api.get('/user/posts')
export const uploadAvatar = (file) => {
  const form = new FormData()
  form.append('file', file)
  return api.post('/user/avatar', form, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

