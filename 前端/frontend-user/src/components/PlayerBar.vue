<template>
  <div class="player-bar" :class="{ 'expanded': isExpanded }">
    <!-- 底部控制栏（始终显示） -->
    <div class="player-controls">
      <!-- 歌曲信息 -->
      <div class="song-info">
        <img 
          :src="audioStore.songInfo.cover || 'https://picsum.photos/60/60?random=1'" 
          class="song-cover" 
          :alt="audioStore.songInfo.title || '歌曲封面'"
        >
        <div class="song-details">
          <div class="song-title">{{ audioStore.songInfo.title }}</div>
          <div class="song-artist">{{ audioStore.songInfo.artist }}</div>
        </div>
      </div>

      <!-- 核心控制区 -->
      <div class="player-core">
        <div class="control-buttons">
          <button class="btn" @click="togglePlay">
            {{ audioStore.isPlaying ? '❚❚' : '▶' }}
          </button>
        </div>
        <div class="progress-container">
          <span class="time">{{ formatTime(audioStore.currentTime) }}</span>
          <div class="progress-bar" @click="updateProgress">
            <div 
              class="progress" 
              :style="{ width: audioStore.duration ? (audioStore.currentTime / audioStore.duration) * 100 + '%' : '0%' }"
            ></div>
            <div class="progress-knob" :style="{ left: audioStore.duration ? (audioStore.currentTime / audioStore.duration) * 100 + '%' : '0%' }"></div>
          </div>
          <span class="time">{{ formatTime(audioStore.duration) }}</span>
        </div>
      </div>

      <!-- 操作按钮 -->
      <div class="player-actions">
        <button class="expand-btn" @click="toggleExpand">
          {{ isExpanded ? '↓' : '↑' }}
        </button>
      </div>
    </div>

    <!-- 全屏播放区域（展开时显示） -->
    <div class="fullscreen-area" v-if="isExpanded">
      <div class="fullscreen-content">
        <!-- 左侧：歌曲信息和控制 -->
        <div class="visualization-left">
          <img 
            :src="audioStore.songInfo.cover || 'https://picsum.photos/400/400?random=1'" 
            class="fullscreen-cover" 
            :alt="audioStore.songInfo.title || '全屏歌曲封面'"
          >
          <h2 class="fullscreen-title">{{ audioStore.songInfo.title }}</h2>
          <p class="fullscreen-artist">{{ audioStore.songInfo.artist }} - {{ audioStore.songInfo.album }}</p>
          
          <!-- 简化的控制面板 -->
          <div class="visualization-controls">
            <div class="control-row">
              <label>动态范围：</label>
              <input 
                type="range" 
                v-model="dynamicRange" 
                min="20" 
                max="80" 
                step="5"
                class="sensitivity-slider"
              >
              <span>{{ dynamicRange }}dB</span>
            </div>
            
            <div class="control-row">
              <button @click="toggleAnimation" class="animation-toggle">
                {{ animationRunning ? '暂停分析' : '开始分析' }}
              </button>
              <button @click="resetVisualizer" class="reset-btn">重置</button>
              <button @click="toggleFreeze" class="freeze-btn">
                {{ freezeDisplay ? '解冻' : '冻结' }}
              </button>
            </div>
          </div>
          
          <!-- 波形统计信息 -->
          <div class="spectrum-stats">
            <div class="stat-row">
              <span class="stat-label">持续时间：</span>
              <span class="stat-value">{{ formatTime(audioStore.duration) }}</span>
            </div>
            <div class="stat-row">
              <span class="stat-label">采样率：</span>
              <span class="stat-value">{{ sampleRate || 44100 }} Hz</span>
            </div>
            <div class="stat-row">
              <span class="stat-label">动态范围：</span>
              <span class="stat-value">{{ dynamicRange }} dB</span>
            </div>
          </div>
        </div>
        
        <!-- 右侧：波形可视化 -->
        <div class="visualization-right">
          <!-- 波形显示区域 -->
          <div class="visualization-container">
            <canvas ref="canvasRef" class="visualization-canvas"></canvas>
            
            <!-- 时间刻度 -->
            <div class="time-scale">
              <div class="scale-values">
                <span v-for="time in timeScaleMarkers" :key="time">
                  {{ formatTimeShort(time) }}
                </span>
              </div>
              <div class="scale-label">时间 (s)</div>
            </div>
            
            <!-- 波形分析信息 -->
            <div class="spectrogram-info">
              <h3>波形分析</h3>
              <p>FFT大小：{{ fftSize }} 点</p>
              <p>采样率：{{ sampleRate || 44100 }} Hz</p>
              <p>动态范围：{{ dynamicRange }} dB</p>
            </div>
          </div>
          
          <!-- 简化的控制按钮 -->
          <div class="fullscreen-controls">
            <button class="btn play-btn large" @click="togglePlay">
              {{ audioStore.isPlaying ? '❚❚' : '▶' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 音频播放核心（隐藏的audio标签） -->
    <audio 
      ref="audioRef"
      @timeupdate="handleTimeUpdate"
      @ended="handleEnded"
      @loadedmetadata="handleLoadedMetadata"
      @error="handleAudioError"
      preload="metadata"
      crossorigin="anonymous"  
    ></audio>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, watch, nextTick, computed } from 'vue'
import { useAudioStore } from '../store/audio'

// 引入音频全局状态
const audioStore = useAudioStore()

// Canvas元素引用
const audioRef = ref(null)
const canvasRef = ref(null)

// 控制是否全屏展开
const isExpanded = ref(false)
const freezeDisplay = ref(false)

// 音频分析相关变量
const audioContext = ref(null)
const analyser = ref(null)
const source = ref(null)
const animationId = ref(null)
const animationRunning = ref(false)
const sampleRate = ref(44100)

// 波形图配置
const dynamicRange = ref(60) // dB
const fftSize = ref(2048)

// 音频数据
const timeData = ref(new Float32Array(2048))

// 时间刻度
const timeScaleMarkers = computed(() => {
  const markers = []
  const maxTime = audioStore.duration || 10
  for (let i = 0; i <= 5; i++) {
    markers.push((maxTime * i) / 5)
  }
  return markers
})

// ========== 核心：监听全局状态变化 ==========
watch(
  () => audioStore.audioUrl,
  (newUrl) => {
    if (newUrl && audioRef.value) {
      resetPlayer()
      audioRef.value.src = newUrl
      audioRef.value.crossOrigin = 'anonymous'
      audioRef.value.load()
      
      initAudioAnalysis()
      
      if (audioStore.isPlaying) {
        audioRef.value.play().catch(err => {
          console.error('自动播放失败:', err)
          audioStore.togglePlayStatus()
        })
      }
    }
  },
  { immediate: true }
)

// 监听播放状态
watch(
  () => audioStore.isPlaying,
  (isPlaying) => {
    if (!audioRef.value) return
    try {
      if (isPlaying) {
        audioRef.value.play()
        if (!animationRunning.value) {
          startVisualization()
        }
      } else {
        audioRef.value.pause()
        if (animationRunning.value) {
          stopVisualization()
        }
      }
    } catch (err) {
      console.error('播放状态同步失败:', err)
    }
  },
  { immediate: true }
)

// 监听配置变化
watch([dynamicRange], () => {
  if (animationRunning.value) {
    drawVisualization()
  }
})

// ========== 音频分析方法 ==========
// 初始化音频分析器
const initAudioAnalysis = () => {
  if (analyser.value && audioContext.value) {
    stopVisualization()
    if (source.value) {
      source.value.disconnect()
    }
  }
  
  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext
    if (!AudioContextClass) {
      console.warn('浏览器不支持Web Audio API')
      return
    }
    
    audioContext.value = new AudioContextClass()
    sampleRate.value = audioContext.value.sampleRate
    analyser.value = audioContext.value.createAnalyser()
    
    // 配置分析器
    analyser.value.fftSize = fftSize.value
    analyser.value.smoothingTimeConstant = 0.8
    
    // 获取缓冲区大小
    timeData.value = new Float32Array(analyser.value.fftSize)
    
  } catch (error) {
    console.error('初始化音频分析器失败:', error)
  }
}

// 连接音频源到分析器
const connectAudioSource = () => {
  if (!audioRef.value || !audioContext.value || !analyser.value) return
  
  try {
    if (audioContext.value.state === 'suspended') {
      audioContext.value.resume()
    }
    
    source.value = audioContext.value.createMediaElementSource(audioRef.value)
    source.value.connect(analyser.value)
    analyser.value.connect(audioContext.value.destination)
    
  } catch (error) {
    console.error('连接音频源失败:', error)
  }
}

// ========== 波形图绘制方法 ==========
// 启动可视化
const startVisualization = () => {
  if (!canvasRef.value || !analyser.value) {
    console.warn('Canvas或分析器未初始化')
    return
  }
  
  connectAudioSource()
  
  animationRunning.value = true
  animateVisualization()
}

// 停止可视化
const stopVisualization = () => {
  animationRunning.value = false
  if (animationId.value) {
    cancelAnimationFrame(animationId.value)
    animationId.value = null
  }
}

// 动画循环
const animateVisualization = () => {
  if (!animationRunning.value || !analyser.value) return
  
  // 获取波形数据
  analyser.value.getFloatTimeDomainData(timeData.value)
  
  // 绘制波形图
  if (!freezeDisplay.value) {
    drawVisualization()
  }
  
  animationId.value = requestAnimationFrame(animateVisualization)
}

// 绘制波形图
const drawVisualization = () => {
  const canvas = canvasRef.value
  if (!canvas) return
  
  const ctx = canvas.getContext('2d')
  const width = canvas.width
  const height = canvas.height
  
  // 清空画布
  ctx.fillStyle = '#121212'
  ctx.fillRect(0, 0, width, height)
  
  // 绘制波形图
  const centerY = height / 2
  const sliceWidth = width / timeData.value.length
  
  // 绘制波形背景
  ctx.beginPath()
  ctx.moveTo(0, centerY)
  for (let i = 0; i < timeData.value.length; i++) {
    const value = timeData.value[i]
    const x = i * sliceWidth
    const y = centerY + value * centerY * 0.8
    
    ctx.lineTo(x, y)
  }
  ctx.lineTo(width, centerY)
  ctx.fillStyle = 'rgba(29, 185, 84, 0.2)'
  ctx.fill()
  
  // 绘制波形轮廓
  ctx.beginPath()
  ctx.lineWidth = 2
  ctx.strokeStyle = '#1DB954'
  
  for (let i = 0; i < timeData.value.length; i++) {
    const value = timeData.value[i]
    const x = i * sliceWidth
    const y = centerY + value * centerY * 0.8
    
    if (i === 0) {
      ctx.moveTo(x, y)
    } else {
      ctx.lineTo(x, y)
    }
  }
  
  ctx.stroke()
  
  // 绘制中心线
  ctx.beginPath()
  ctx.lineWidth = 1
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.1)'
  ctx.moveTo(0, centerY)
  ctx.lineTo(width, centerY)
  ctx.stroke()
  
  // 绘制网格
  drawGrid(ctx, width, height)
}

// 绘制网格
const drawGrid = (ctx, width, height) => {
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)'
  ctx.lineWidth = 1
  
  // 水平网格线
  const gridStepY = height / 8
  for (let i = 1; i < 8; i++) {
    const y = gridStepY * i
    ctx.beginPath()
    ctx.moveTo(0, y)
    ctx.lineTo(width, y)
    ctx.stroke()
  }
  
  // 垂直网格线
  const gridStepX = width / 10
  for (let i = 1; i < 10; i++) {
    const x = gridStepX * i
    ctx.beginPath()
    ctx.moveTo(x, 0)
    ctx.lineTo(x, height)
    ctx.stroke()
  }
}

// ========== 控制方法 ==========
// 切换展开/收起
const toggleExpand = () => {
  isExpanded.value = !isExpanded.value
  document.body.style.overflow = isExpanded.value ? 'hidden' : ''
  
  if (isExpanded.value && canvasRef.value) {
    nextTick(() => {
      resizeCanvas()
    })
  }
}

// 调整Canvas尺寸
const resizeCanvas = () => {
  if (!canvasRef.value) return
  
  const container = canvasRef.value.parentElement
  if (!container) return
  
  const width = container.clientWidth
  const height = container.clientHeight
  
  canvasRef.value.width = width
  canvasRef.value.height = height
  
  // 重新绘制
  drawVisualization()
}

// 切换动画
const toggleAnimation = () => {
  if (animationRunning.value) {
    stopVisualization()
  } else {
    startVisualization()
  }
}

// 切换冻结显示
const toggleFreeze = () => {
  freezeDisplay.value = !freezeDisplay.value
}

// 重置可视化器
const resetVisualizer = () => {
  stopVisualization()
  dynamicRange.value = 60
  initAudioAnalysis()
  
  if (audioStore.isPlaying) {
    startVisualization()
  }
}

// 播放/暂停切换
const togglePlay = async () => {
  if (!audioRef.value) return
  
  try {
    if (audioStore.isPlaying) {
      audioRef.value.pause()
      stopVisualization()
    } else {
      await audioRef.value.play()
      if (audioContext.value && audioContext.value.state === 'suspended') {
        await audioContext.value.resume()
      }
      startVisualization()
    }
    audioStore.togglePlayStatus()
  } catch (error) {
    console.error('播放/暂停失败:', error)
    alert('音频播放失败，请检查：\n1. MinIO链接是否有效\n2. MinIO是否开启跨域\n3. 文件是否为合法音频格式\n4. MinIO桶的访问权限')
  }
}

// ========== 音频事件处理方法 ==========
const handleEnded = () => {
  audioStore.isPlaying = false
  audioStore.currentTime = 0
  stopVisualization()
}

const handleTimeUpdate = () => {
  if (!audioRef.value) return
  audioStore.updateCurrentTime(audioRef.value.currentTime)
}

const handleLoadedMetadata = () => {
  if (!audioRef.value) return
  audioStore.updateDuration(audioRef.value.duration || 0)
}

const handleAudioError = (e) => {
  console.error('音频错误:', e)
  alert('音频加载失败，请检查：\n1. MinIO链接是否有效\n2. MinIO是否开启跨域\n3. 文件是否为合法音频格式\n4. MinIO桶的访问权限')
}

// 更新播放进度
const updateProgress = (e) => {
  if (!audioStore.duration || !audioRef.value) return
  
  const barWidth = e.currentTarget.clientWidth
  const clickPosition = e.offsetX
  const newTime = (clickPosition / barWidth) * audioStore.duration
  audioRef.value.currentTime = newTime
  audioStore.updateCurrentTime(newTime)
}

// 格式化时间
const formatTime = (time) => {
  if (isNaN(time) || time === Infinity) return '00:00'
  
  const minutes = Math.floor(time / 60)
  const seconds = Math.floor(time % 60)
  return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`
}

// 格式化短时间（用于刻度）
const formatTimeShort = (time) => {
  if (time < 60) {
    return `${time.toFixed(1)}s`
  } else {
    const minutes = Math.floor(time / 60)
    const seconds = Math.floor(time % 60)
    return `${minutes}:${seconds.toString().padStart(2, '0')}`
  }
}

// 重置播放器状态
const resetPlayer = () => {
  audioStore.isPlaying = false
  audioStore.currentTime = 0
  stopVisualization()
  
  if (audioRef.value) {
    audioRef.value.pause()
    audioRef.value.currentTime = 0
  }
}

// 监听窗口大小变化
const handleResize = () => {
  if (canvasRef.value && isExpanded.value) {
    resizeCanvas()
  }
}

// 初始化
onMounted(() => {
  console.log('波形图播放器初始化')
  
  window.addEventListener('resize', handleResize)
  initAudioAnalysis()
})

// 清理资源
onUnmounted(() => {
  stopVisualization()
  window.removeEventListener('resize', handleResize)
  
  if (audioContext.value) {
    audioContext.value.close()
  }
})
</script>

<style>
/* 全局深色模式变量 */
:root {
  --am-black: #000000;
  --am-dark-gray: #121212;
  --am-medium-gray: #282828;
  --am-light-gray: #535353;
  --am-primary: #1DB954;
  --am-secondary: #FF6B6B;
  --am-tertiary: #4ECDC4;
  --am-accent: #FFD700;
  --am-text-white: #FFFFFF;
  --am-text-gray: #B3B3B3;
  --am-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
  --am-glow: 0 0 20px rgba(29, 185, 84, 0.3);
  --am-radius-sm: 4px;
  --am-radius-md: 8px;
  --am-radius-lg: 12px;
  --am-radius-full: 50%;
}

/* 基础样式重置 */
.player-bar * {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
  font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
}

/* 播放器主体 */
.player-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  height: 80px;
  background: var(--am-medium-gray);
  border-top: 1px solid var(--am-dark-gray);
  z-index: 9999;
  transition: height 0.3s ease;
  box-shadow: var(--am-shadow);
  color: var(--am-text-white);
}

.player-bar.expanded {
  height: 100vh;
  background: var(--am-dark-gray);
}

/* 底部控制栏 */
.player-bar .player-controls {
  display: flex;
  align-items: center;
  height: 80px;
  padding: 0 20px;
  gap: 20px;
  background: var(--am-medium-gray);
}

/* 歌曲信息 */
.player-bar .song-info {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 250px;
}

.player-bar .song-cover {
  width: 50px;
  height: 50px;
  border-radius: var(--am-radius-sm);
  object-fit: cover;
  box-shadow: var(--am-shadow);
  transition: transform 0.2s ease;
}

.player-bar .song-cover:hover {
  transform: scale(1.02);
}

.player-bar .song-details {
  overflow: hidden;
}

.player-bar .song-title {
  font-size: 14px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: var(--am-text-white);
  margin-bottom: 2px;
}

.player-bar .song-artist {
  font-size: 12px;
  color: var(--am-text-gray);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 核心控制区 */
.player-bar .player-core {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.player-bar .control-buttons {
  display: flex;
  align-items: center;
  gap: 20px;
}

.player-bar .btn {
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 16px;
  color: var(--am-text-gray);
  transition: all 0.2s ease;
}

.player-bar .btn:hover {
  color: var(--am-text-white);
  transform: scale(1.05);
}

.player-bar .play-btn {
  width: 36px;
  height: 36px;
  border-radius: var(--am-radius-full);
  background: var(--am-text-white);
  color: var(--am-black);
  font-size: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.player-bar .play-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 0 10px rgba(255, 255, 255, 0.3);
}

/* 进度条 */
.player-bar .progress-container {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  max-width: 600px;
}

.player-bar .time {
  font-size: 12px;
  color: var(--am-text-gray);
  width: 40px;
  text-align: center;
}

.player-bar .progress-bar {
  flex: 1;
  height: 4px;
  background: var(--am-light-gray);
  border-radius: 2px;
  cursor: pointer;
  position: relative;
  transition: background 0.2s ease;
}

.player-bar .progress-bar:hover {
  background: var(--am-primary);
}

.player-bar .progress {
  height: 100%;
  background: var(--am-primary);
  border-radius: 2px;
  transition: width 0.1s linear;
}

.player-bar .progress-knob {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 12px;
  height: 12px;
  border-radius: var(--am-radius-full);
  background: var(--am-text-white);
  opacity: 0;
  transition: opacity 0.2s ease;
}

.player-bar .progress-bar:hover .progress-knob {
  opacity: 1;
}

/* 操作按钮 */
.player-bar .player-actions {
  width: 100px;
  display: flex;
  justify-content: flex-end;
}

.player-bar .expand-btn {
  font-size: 20px;
  color: var(--am-text-gray);
  background: none;
  border: none;
  cursor: pointer;
  transition: color 0.2s;
}

.player-bar .expand-btn:hover {
  color: var(--am-text-white);
}

/* 全屏播放区域 */
.player-bar .fullscreen-area {
  position: absolute;
  top: 80px;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--am-dark-gray);
  padding: 30px;
  overflow: auto;
  display: flex;
  align-items: center;
  justify-content: center;
}

.player-bar .fullscreen-content {
  max-width: 1600px;
  width: 100%;
  margin: 0 auto;
  display: flex;
  gap: 40px;
  padding: 0;
  background: var(--am-dark-gray);
}

/* 左侧面板 */
.player-bar .visualization-left {
  flex: 0 0 380px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.player-bar .fullscreen-cover {
  width: 100%;
  aspect-ratio: 1;
  border-radius: var(--am-radius-lg);
  object-fit: cover;
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.6);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}

.player-bar .fullscreen-cover:hover {
  transform: scale(1.02);
  box-shadow: 0 12px 50px rgba(0, 0, 0, 0.7);
}

.player-bar .fullscreen-title {
  font-size: 26px;
  color: var(--am-text-white);
  font-weight: 600;
  text-align: center;
  margin: 10px 0 5px;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.3);
}

.player-bar .fullscreen-artist {
  font-size: 16px;
  color: var(--am-text-gray);
  text-align: center;
  line-height: 1.4;
  opacity: 0.8;
}

/* 波形控制面板 */
.player-bar .visualization-controls {
  background: var(--am-medium-gray);
  border-radius: var(--am-radius-lg);
  padding: 25px;
  box-shadow: var(--am-shadow);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.player-bar .control-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.player-bar .control-row:last-child {
  margin-bottom: 0;
}

.player-bar .control-row label {
  flex: 0 0 100px;
  color: var(--am-text-white);
  font-size: 14px;
  font-weight: 500;
  opacity: 0.9;
}

/* 滑块样式 */
.player-bar .sensitivity-slider {
  flex: 1;
  height: 6px;
  background: var(--am-light-gray);
  border-radius: 3px;
  outline: none;
  transition: background 0.2s;
  appearance: none;
}

.player-bar .sensitivity-slider::-webkit-slider-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--am-primary);
  cursor: pointer;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
  transition: all 0.2s;
  appearance: none;
}

.player-bar .sensitivity-slider::-webkit-slider-thumb:hover {
  background: #1ed760;
  transform: scale(1.1);
}

.player-bar .sensitivity-slider::-moz-range-thumb {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--am-primary);
  cursor: pointer;
  border: none;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
}

.player-bar .control-row span {
  flex: 0 0 50px;
  text-align: right;
  color: var(--am-text-white);
  font-size: 14px;
  font-weight: 500;
}

/* 按钮样式 */
.player-bar .control-row button {
  flex: 1;
  padding: 12px;
  font-size: 14px;
  font-weight: 500;
  border: none;
  border-radius: var(--am-radius-sm);
  cursor: pointer;
  transition: all 0.2s ease;
}

.player-bar .animation-toggle {
  background: var(--am-primary);
  color: white;
}

.player-bar .animation-toggle:hover {
  background: #1ed760;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(29, 185, 84, 0.3);
}

.player-bar .reset-btn {
  background: var(--am-light-gray);
  color: white;
}

.player-bar .reset-btn:hover {
  background: var(--am-text-gray);
  transform: translateY(-2px);
}

.player-bar .freeze-btn {
  background: var(--am-tertiary);
  color: white;
}

.player-bar .freeze-btn:hover {
  background: #5de7d7;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(78, 205, 196, 0.3);
}

/* 波形统计信息 */
.player-bar .spectrum-stats {
  background: var(--am-medium-gray);
  border-radius: var(--am-radius-lg);
  padding: 25px;
  box-shadow: var(--am-shadow);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.player-bar .stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 15px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.player-bar .stat-row:last-child {
  margin-bottom: 0;
  padding-bottom: 0;
  border-bottom: none;
}

.player-bar .stat-label {
  color: var(--am-text-gray);
  font-size: 14px;
  opacity: 0.8;
}

.player-bar .stat-value {
  color: var(--am-text-white);
  font-size: 16px;
  font-weight: 600;
  font-family: 'Courier New', monospace;
}

/* 右侧可视化区域 */
.player-bar .visualization-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.player-bar .visualization-container {
  flex: 1;
  background: var(--am-black);
  border-radius: var(--am-radius-lg);
  overflow: hidden;
  position: relative;
  box-shadow: 0 10px 50px rgba(0, 0, 0, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.player-bar .visualization-canvas {
  width: 100%;
  height: 100%;
  display: block;
}

/* 时间刻度 */
.player-bar .time-scale {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 40px;
  background: linear-gradient(0deg, rgba(0, 0, 0, 0.8), transparent);
  padding: 10px 60px 10px 60px;
  display: flex;
  justify-content: space-between;
}

.player-bar .time-scale .scale-values {
  display: flex;
  justify-content: space-between;
  width: 100%;
}

.player-bar .time-scale .scale-values span {
  color: var(--am-text-gray);
  font-size: 11px;
  opacity: 0.7;
}

.player-bar .time-scale .scale-label {
  position: absolute;
  right: 20px;
  bottom: 10px;
  writing-mode: horizontal-tb;
  transform: none;
  margin: 0;
  color: var(--am-text-gray);
  font-size: 12px;
}

/* 波形分析信息 */
.player-bar .spectrogram-info {
  position: absolute;
  top: 20px;
  right: 20px;
  background: rgba(0, 0, 0, 0.85);
  backdrop-filter: blur(10px);
  border-radius: var(--am-radius-md);
  padding: 20px;
  color: var(--am-text-white);
  max-width: 250px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}

.player-bar .spectrogram-info h3 {
  color: var(--am-accent);
  margin: 0 0 15px 0;
  font-size: 18px;
}

.player-bar .spectrogram-info p {
  margin: 8px 0;
  font-size: 13px;
  color: var(--am-text-gray);
  line-height: 1.4;
}

/* 全屏控制按钮 */
.player-bar .fullscreen-controls {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 25px;
}

.player-bar .play-btn.large {
  width: 90px;
  height: 90px;
  font-size: 32px;
  background: var(--am-primary);
  color: white;
  box-shadow: var(--am-glow);
}

.player-bar .play-btn.large:hover {
  background: #1ed760;
  transform: scale(1.05);
  box-shadow: 0 0 30px rgba(29, 185, 84, 0.5);
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .player-bar .fullscreen-content {
    flex-direction: column;
    max-width: 100%;
  }
  
  .player-bar .visualization-left {
    flex: none;
    width: 100%;
  }
  
  .player-bar .fullscreen-cover {
    max-width: 300px;
    margin: 0 auto;
  }
  
  .player-bar .spectrogram-info {
    position: relative;
    top: auto;
    right: auto;
    max-width: 100%;
    margin-top: 20px;
  }
}

@media (max-width: 768px) {
  .player-bar .player-controls {
    padding: 0 10px;
    gap: 10px;
  }
  
  .player-bar .song-info {
    width: 180px;
  }
  
  .player-bar .player-actions {
    width: 60px;
  }
  
  .player-bar .fullscreen-area {
    padding: 15px;
  }
  
  .player-bar .visualization-controls {
    padding: 20px;
  }
  
  .player-bar .control-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .player-bar .control-row label {
    flex: none;
  }
  
  .player-bar .sensitivity-slider {
    width: 100%;
  }
  
  .player-bar .control-row button {
    width: 100%;
    margin-bottom: 10px;
  }
  
  .player-bar .control-row button:last-child {
    margin-bottom: 0;
  }
  
  .player-bar .fullscreen-controls {
    gap: 15px;
  }
  
  .player-bar .play-btn.large {
    width: 70px;
    height: 70px;
    font-size: 24px;
  }
}
</style>