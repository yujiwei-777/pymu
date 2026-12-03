import { api } from './http'

// 复制 audioSeparate.js 里的 handleApiResponse 函数（保证逻辑统一）
const handleApiResponse = async (requestPromise) => {
  try {
    const response = await requestPromise
    const originalData = response.data || {}
    
    return {
      ...originalData, // 透传后端的所有字段（包括 evaluation_history）
      message: originalData.msg || originalData.message || '操作成功'
    }
  } catch (error) {
    const status = error.response?.status || 0
    const message = error.response?.data?.message || error.response?.data?.msg ||
      (status ? 'AI 服务调用失败' : '无法连接到 AI 服务')
    
    return {
      success: false,
      data: error.response?.data || {},
      message,
      status
    }
  }
}

/**
 * 执行AI自博弈核心接口
 * @param {Object} payload - 请求参数
 * @param {string} payload.user_prompt - 用户原始对话/需求文本（必填）
 * @param {Array<string>} [payload.preferred_ais] - 优先使用的AI列表（可选）
 * @returns {Promise} - 返回标准化响应Promise
 */
export const runAISelfPlay = (payload) => {
  return handleApiResponse(api.post('/ai-self-play/run', payload, { timeout: 180000 }))
}

/**
 * AI自博弈模块健康检查接口
 * @returns {Promise} - 返回标准化响应Promise
 */
export const checkAISelfPlayHealth = () => {
  return handleApiResponse(api.get('/ai-self-play/health'))
}