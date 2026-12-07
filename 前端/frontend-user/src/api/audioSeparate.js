import { api, assetUrl } from './http'

const AUDIO_EXTENSIONS = new Set(['mp3', 'wav', 'flac', 'm4a', 'ogg', 'wma'])

async function handleResponse(promise) {
  try {
    const { data } = await promise
    return { ...data, message: data.data?.msg || data.message }
  } catch (error) {
    const body = error.response?.data
    return {
      success: false,
      data: body?.data || {},
      message: body?.data?.msg || body?.message ||
        (error.response?.status === 413 ? '音频文件过大' : '无法连接音频分离服务')
    }
  }
}

export const uploadAudioFile = (payload) =>
  handleResponse(api.post('/audio-separate/upload', payload, { timeout: 60000 }))

export const runAudioSeparate = (jobId, { retry = false } = {}) =>
  handleResponse(api.post('/audio-separate/separate', null, {
    params: { job_id: jobId, retry: retry ? 1 : undefined }
  }))

export const getAudioSeparateStatus = (jobId, signal) =>
  handleResponse(api.get('/audio-separate/status', { params: { job_id: jobId }, signal }))

export const getAudioDownloadLinks = (jobId) =>
  handleResponse(api.get('/audio-separate/download', { params: { job_id: jobId } }))

export function validateAudioFile(file) {
  if (!(file instanceof File) || file.size === 0) {
    return { valid: false, message: '请选择非空音频文件' }
  }
  const dot = file.name.lastIndexOf('.')
  if (dot < 1 || !AUDIO_EXTENSIONS.has(file.name.slice(dot + 1).toLowerCase())) {
    return { valid: false, message: '仅支持 MP3、WAV、FLAC、M4A、OGG 与 WMA' }
  }
  return { valid: true }
}

export function processAudioPlayLink(link) {
  return assetUrl(link)
}

export function validateAudioLink(link) {
  const path = link.split(/[?#]/)[0]
  const valid = /^(\/|https?:\/\/)/i.test(path) &&
    AUDIO_EXTENSIONS.has(path.split('.').pop().toLowerCase())
  return { valid, message: valid ? '' : '无法识别音频链接' }
}
