import { defineStore } from 'pinia'

// 定义音频全局状态 store
export const useAudioStore = defineStore('audio', {
  state: () => ({
    // 核心：当前播放的音频路径（WAV）
    audioUrl: '',
    // 歌曲信息（用于 PlayerBar 展示）→ 新增 cover 字段
    songInfo: {
      title: "默认歌曲",
      artist: "未知歌手",
      album: "未知专辑",
      cover: "" // 新增：封面图片链接字段（默认空字符串）
    },
    // 播放状态（全局同步）
    isPlaying: false,
    // 当前播放进度（可选，跨页面保留进度）
    currentTime: 0,
    // 音频总时长
    duration: 0
  }),
  actions: {
    /**
     * 更新播放音频（核心方法）
     * @param {string} url - 音频文件路径（MinIO WAV 链接）
     * @param {object} info - 歌曲信息 { title, artist, album, cover }
     */
    updatePlayAudio(url, info = {}) {
      // 重置进度，避免切歌后进度残留
      this.currentTime = 0
      // 更新音频路径和歌曲信息 → 兼容 cover 字段
      this.audioUrl = url
      this.songInfo = {
        title: info.title || "未知歌曲",
        artist: info.artist || "未知歌手",
        album: info.album || "未知专辑",
        cover: info.cover || "" // 新增：接收封面链接（无则为空）
      }
      // 自动触发播放
      this.isPlaying = true
    },
    /**
     * 切换播放/暂停状态
     */
    togglePlayStatus() {
      this.isPlaying = !this.isPlaying
    },
    /**
     * 更新播放进度（PlayerBar 同步到全局）
     * @param {number} time - 当前播放秒数
     */
    updateCurrentTime(time) {
      this.currentTime = time
    },
    /**
     * 更新音频总时长
     * @param {number} time - 总时长秒数
     */
    updateDuration(time) {
      this.duration = time
    }
  }
})