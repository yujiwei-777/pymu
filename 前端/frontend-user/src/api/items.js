import { api } from './http'

export const getItems = (params, { signal } = {}) => api.get('/items', { params, signal })
export const getCategories = () => api.get('/items/categories')
export const getCategoryItems = (category_id, params) => api.get(`/items/categories/${category_id}/items`, { params })
export const getBanners = () => api.get('/items/banners')
export const searchItems = (params) => api.get('/items/search', { params }) // params: { keyword, page, per_page, ... }

export const getItemDetail = (id, { signal } = {}) => api.get(`/items/${id}`, { signal })
export const viewItem = (id) => api.post(`/items/${id}/view`)
export const likeItem = (id) => api.post(`/items/${id}/like`)
export const unlikeItem = (id) => api.delete(`/items/${id}/unlike`)
export const collectItem = (id) => api.post(`/items/${id}/collect`)
export const uncollectItem = (id) => api.delete(`/items/${id}/uncollect`)
export const rateItem = (id, rating) => api.post(`/items/${id}/rate`, { rating })

export const getComments = (id, params) => api.get(`/items/${id}/comments`, { params })
export const addComment = (id, payload) => api.post(`/items/${id}/comments`, payload) // { content, parent_id? }
// 新增：获取单个物品的附件路径
export const getItemAttachmentPath = (id) => api.get(`/items/${id}/attachment`)

// 新增：批量获取物品附件路径（可选）
export const getBatchAttachmentPaths = (itemIds) => {
  // itemIds 为数组，如 [1,2,3]，拼接为逗号分隔的字符串
  const idsStr = itemIds.join(',')
  return api.get('/items/attachments/batch', { params: { item_ids: idsStr } })
}
