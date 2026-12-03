import { api } from './http' // 导入项目基础请求实例（已配置baseURL、拦截器等）

/**
 * 上传音频文件并获取AI分析结果
 * @param {FormData} formData - 包含音频文件的表单数据，需包含audio字段
 * @returns {Promise} 分析结果（包含风格、情感、节奏等信息）
 */
export const analyzeAudio = (formData) => 
  api.post('/ai/audio/analyze', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })

/**
 * 获取音频分析历史记录
 * @param {Object} params - 查询参数
 * @param {number} params.page - 页码（默认1）
 * @param {number} params.per_page - 每页条数（默认10）
 * @returns {Promise} 历史记录列表
 */
export const getAnalysisHistory = (params = {}) => 
  api.get('/ai/audio/history', { 
    params: { page: 1, per_page: 10, ...params }
  })

/**
 * 获取音频特征提取结果（如需单独调用）
 * @param {number} audioId - 音频文件ID
 * @returns {Promise} 特征数据（如频谱、波形等）
 */
export const getAudioFeatures = (audioId) => 
  api.get(`/ai/audio/features/${audioId}`)