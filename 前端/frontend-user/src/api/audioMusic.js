import { api } from './http'

// 音频分析相关接口
const audioApi = {
  /**
   * 【接口1】音频频谱分析 - 上传音频文件并返回频谱/波形分析结果
   * @param {FormData} formData - 包含音频文件的FormData对象（file字段）
   * @returns {Promise<{
   *   success: boolean,
   *   wave_data: number[],
   *   spec_data: number[][],
   *   sample_rate: number,
   *   channels: number,
   *   message?: string
   * }>} 频谱分析结果Promise
   */
  analyzeSpectrum: (formData) => {
    // 参数基础校验
    if (!(formData instanceof FormData) || !formData.get('file')) {
      const error = createError(
        '参数错误：必须传入包含file字段的FormData对象',
        'FormData参数无效',
        { success: false, wave_data: [], spec_data: [], sample_rate: 0, channels: 0 }
      )
      console.error('音频分析上传失败：', error)
      throw error
    }

    return api.post('/audio-analyzer/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30000
    }).then(res => res.data)
      .catch(err => handleRequestError(err, '网络异常，频谱分析失败', { success: false, wave_data: [], spec_data: [], sample_rate: 0, channels: 0 }))
  },

  /**
   * 【接口2】音频风格分析+相似推荐 - 上传音频文件分析风格并返回相似歌曲
   * @param {FormData} formData - 包含音频文件的FormData对象（audio_file字段）
   * @param {number} [limit=5] - 相似歌曲推荐数量（1-10）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: {
   *     style: { name: string, index: number, scores: Record<string, number> },
   *     similar_songs: Array<{ id: number, name: string, artist: string, mp3Url: string, style: number, picUrl: string, value: number }>
   *   } | null
   * }>} 风格分析+推荐结果Promise
   */
  analyzeStyleAndRecommend: (formData, limit = 5) => {
    // 1. 校验FormData和文件字段
    if (!(formData instanceof FormData) || !formData.get('audio_file')) {
      const error = createError('未上传音频文件', 'FormData必须包含audio_file字段', { code: 400, msg: '未上传音频文件', data: null })
      console.error('音频风格分析上传失败：', error)
      throw error
    }

    // 2. 校验推荐数量范围
    const validLimit = Math.max(1, Math.min(10, parseInt(limit, 10) || 5))
    formData.append('limit', validLimit)

    // 3. 校验文件格式（匹配后端ALLOWED_EXTENSIONS）
    const file = formData.get('audio_file')
    const allowedExts = ['wav', 'mp3', 'flac', 'ogg']
    const fileExt = file.name.split('.').pop().toLowerCase()
    if (!allowedExts.includes(fileExt)) {
      const errorMsg = `不支持的文件格式，仅允许：${allowedExts.join('/')}`
      const error = createError(errorMsg, `文件格式${fileExt}不被支持`, { code: 400, msg: errorMsg, data: null })
      console.error('音频风格分析上传失败：', error)
      throw error
    }

    return api.post('/music-nn/upload-analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000 // 音频处理超时设为60秒
    }).then(res => res.data)
      .catch(err => handleRequestError(err, '网络异常，风格分析失败', { code: 500, msg: '网络异常，风格分析失败', data: null }))
  }
}

// 音乐推荐相关接口
const musicRecommendApi = {
  /**
   * 基于索引推荐相似音乐（匹配/music-nn/predict）
   * @param {Object} params - 推荐参数
   * @param {number} params.music_index - 音乐索引（0-999，必填）
   * @param {number} [params.sample_rate=22050] - 采样率（可选）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: {
   *     music_index: number,
   *     predict_genre: string,
   *     all_genres: string[],
   *     recommend_list: Array<{ id: number, name: string, artist: string, mp3Url: string, style: number, picUrl: string, value: number }>
   *   } | null
   * }>} 推荐结果Promise
   */
  byIndex: (params) => {
    // 参数校验
    if (!params || typeof params.music_index !== 'number') {
      const error = createError('音乐索引必须是0-999之间的整数', 'music_index参数缺失或不是数字', { code: 400, msg: '音乐索引必须是0-999之间的整数', data: null })
      console.error('相似音乐推荐失败：', error)
      throw error
    }

    const { music_index } = params
    if (music_index < 0 || music_index > 999) {
      const errorMsg = `音乐索引${music_index}超出风格映射范围（最大999）`
      const error = createError(errorMsg, `音乐索引${music_index}超出范围`, { code: 400, msg: errorMsg, data: null })
      console.error('相似音乐推荐失败：', error)
      throw error
    }

    return api.post('/music-nn/predict', params)
      .then(res => res.data)
      .catch(err => handleRequestError(err, '相似音乐推荐请求失败', { code: 500, msg: '相似音乐推荐请求失败', data: null }))
  },

  /**
   * 按风格推荐音乐（匹配/music-nn/recommend）
   * @param {Object} params - 推荐参数
   * @param {string} params.genre - 目标风格（必填，如classical/rock/pop等）
   * @param {number} [params.limit=5] - 推荐数量（1-20）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: {
   *     target_genre: string,
   *     target_genre_index: number,
   *     limit: number,
   *     recommend_list: Array<{ id: number, name: string, artist: string, mp3Url: string, style: number, picUrl: string, value: number }>
   *   } | null
   * }>} 风格推荐结果Promise
   */
  byGenre: (params) => {
    // 参数校验
    if (!params || !params.genre) {
      const error = createError('请求参数缺失：genre', 'genre参数缺失', { code: 400, msg: '请求参数缺失：genre', data: null })
      console.error('风格推荐失败：', error)
      throw error
    }

    const { genre, limit = 5 } = params
    // 校验推荐数量范围
    const validLimit = Math.max(1, Math.min(20, parseInt(limit, 10) || 5))
    // 格式化风格参数（小写+去空格，匹配后端处理逻辑）
    const validGenre = genre.trim().toLowerCase()

    return api.post('/music-nn/recommend', { genre: validGenre, limit: validLimit })
      .then(res => res.data)
      .catch(err => handleRequestError(err, '风格推荐请求失败', { code: 500, msg: '风格推荐请求失败', data: null }))
  },

  /**
   * 获取随机音乐列表（匹配/music-nn/random）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: Array<{ id: number, name: string, artist: string, mp3Url: string, style: number, picUrl: string, value: number }>
   * }>} 随机音乐列表Promise
   */
  getRandomList: () => {
    return api.get('/music-nn/random')
      .then(res => res.data)
      .catch(err => handleRequestError(err, '获取随机音乐列表失败', { code: 500, msg: '获取随机音乐列表失败', data: [] }))
  },

  /**
   * 获取单首随机音乐（匹配/music-nn/single）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: { music_index: number, genre: string, music_url: string } | null
   * }>} 单首随机音乐Promise
   */
  getRandomSingle: () => {
    return api.get('/music-nn/single')
      .then(res => res.data)
      .catch(err => handleRequestError(err, '获取单首随机音乐失败', { code: 500, msg: '获取单首随机音乐失败', data: null }))
  },

  /**
   * 根据初始索引获取音乐列表（匹配/music-nn/list/<initial>）
   * @param {number} initial - 初始索引（0-999）
   * @returns {Promise<{
   *   code: number,
   *   msg: string,
   *   data: Array<{ id: number, name: string, artist: string, mp3Url: string, style: number, picUrl: string, value: number }>
   * }>} 音乐列表Promise
   */
  getListByInitial: (initial) => {
    // 参数校验
    if (typeof initial !== 'number' || initial < 0 || initial > 999) {
      const errorMsg = '初始索引必须是0-999之间的整数'
      const error = createError(errorMsg, `初始索引${initial}超出范围`, { code: 400, msg: errorMsg, data: [] })
      console.error('获取音乐列表失败：', error)
      throw error
    }

    return api.get(`/music-nn/list/${initial}`)
      .then(res => res.data)
      .catch(err => handleRequestError(err, '根据初始索引获取音乐列表失败', { code: 500, msg: '根据初始索引获取音乐列表失败', data: [] }))
  }
}

// 辅助接口
const helperApi = {
  /**
   * 获取所有可用的音乐风格列表（从class_mapping获取）
   * @returns {Promise<string[]>} 风格列表Promise
   */
  getAvailableGenres: () => {
    // 尝试从接口获取，失败则返回默认列表
    return musicRecommendApi.getRandomSingle()
      .then(() => []) // 实际项目中替换为真实接口逻辑
      .catch(() => ['classical', 'country', 'disco', 'hiphop', 'jazz', 'metal', 'pop', 'reggae', 'rock', 'blues'])
  },

  /**
   * 获取当前可用的最大音乐索引（从class_mapping长度获取）
   * @returns {Promise<number>} 最大音乐索引Promise
   */
  getMaxIndex: () => {
    // 实际项目中替换为真实接口逻辑
    return Promise.resolve(999)
  }
}

// 工具函数：创建统一格式的错误对象
const createError = (dataMsg, message, data) => {
  return {
    response: { data: { ...data, message: dataMsg, msg: dataMsg } },
    message
  }
}

// 工具函数：统一处理请求错误
const handleRequestError = (error, defaultMsg, defaultData) => {
  console.error('请求失败：', error)
  const errData = {
    ...defaultData,
    code: error.response?.data?.code || defaultData.code,
    msg: error.response?.data?.msg || defaultMsg,
    message: error.response?.data?.message || defaultMsg
  }
  throw {
    response: { data: errData },
    message: error.message
  }
}

// 整合所有接口
const audioMusicApi = {
  // 音频分析
  ...audioApi,
  // 音乐推荐
  ...musicRecommendApi,
  // 辅助接口
  ...helperApi
}

// 导出单个接口方法（按需导入）
export const {
  // 音频分析
  analyzeSpectrum,
  analyzeStyleAndRecommend,
  // 音乐推荐
  byIndex: recommendMusicByIndex,
  byGenre: recommendMusicByGenre,
  getRandomList: getRandomMusicList,
  getRandomSingle: getRandomSingleMusic,
  getListByInitial: getMusicListByInitialIndex,
  // 辅助接口
  getAvailableGenres: getAvailableMusicGenres,
  getMaxIndex: getMaxMusicIndex
} = audioMusicApi

// 导出默认对象（批量导入）
export default audioMusicApi