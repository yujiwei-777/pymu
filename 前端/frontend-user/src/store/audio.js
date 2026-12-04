import { defineStore } from 'pinia'

export const useAudioStore = defineStore('audio', {
  state: () => ({
    audioUrl: '',
    songInfo: { title: '未选择歌曲', artist: '未知歌手', album: '未知专辑', cover: '' },
    playRequest: 0,
    isPlaying: false,
    currentTime: 0,
    duration: 0
  }),
  actions: {
    updatePlayAudio(url, info = {}) {
      if (!url) return
      if (this.audioUrl !== url) {
        this.currentTime = 0
        this.duration = 0
      }
      this.audioUrl = url
      this.songInfo = {
        title: info.title || '未知歌曲',
        artist: info.artist || '未知歌手',
        album: info.album || '未知专辑',
        cover: info.cover || ''
      }
      this.playRequest += 1
    }
  }
})
