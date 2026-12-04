import { api } from './http'

export const getPopular = (params) => api.get('/recommend/popular', { params })
export const getNew = (params) => api.get('/recommend/new', { params })
export const getPersonalized = (params) => api.get('/recommend/personalized', { params })
export const getItemBased = (item_id, { signal } = {}) => api.get(`/recommend/item-based/${item_id}`, { signal })

