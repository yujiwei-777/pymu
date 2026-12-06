import { api } from './http'

export const getPopular = (params, { signal } = {}) => api.get('/recommend/popular', { params, signal })
export const getNew = (params) => api.get('/recommend/new', { params })
export const getPersonalized = (params, { signal } = {}) => api.get('/recommend/personalized', { params, signal })
export const getItemBased = (item_id, { signal } = {}) => api.get(`/recommend/item-based/${item_id}`, { signal })

