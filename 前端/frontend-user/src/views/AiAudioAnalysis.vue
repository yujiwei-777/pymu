<template>
  <div class="ai-audio-analysis">
    <div class="container">
      <h1>AI音频分析 & 音乐推荐</h1>
      
      <!-- 左右分栏布局 -->
      <div class="main-layout">
        <!-- 左侧 AI助手（替换后的新版） -->
        <div class="ai-assistant">
          <div class="chat-card">
            <h2>AI助手</h2>

            <!-- 聊天窗口 -->
            <div class="chat-container">
              <!-- 聊天记录 -->
              <div class="chat-messages" ref="chatMessagesRef">
                <div
                  v-for="(msg, index) in chatMessages"
                  :key="index"
                  :class="['message-item', msg.role]"
                >
                  <div class="avatar">
                    {{ msg.role === 'user' ? '我' : '助手' }}
                  </div>
                  <div class="message-content">{{ msg.content }}</div>
                </div>
              </div>

              <!-- 输入框 -->
              <div class="chat-input">
                <el-input
                  v-model="inputMessage"
                  placeholder="输入问题询问音频分析/音乐推荐相关建议..."
                  @keyup.enter="sendMessage"
                  clearable
                />
                <el-button
                  type="primary"
                  @click="sendMessage"
                  :loading="isSending"
                  class="send-btn"
                >
                  发送
                </el-button>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 右侧 音频分析+音乐推荐区域（保留原有功能） -->
        <div class="audio-main">
          <!-- 1. 音频频谱分析 -->
          <div class="section-card">
            <h2>音频频谱分析</h2>
            <el-upload
              class="upload-area"
              action=""
              :auto-upload="false"
              :on-change="handleFileChangeForSpectrum"
              accept=".wav,.flac,.ogg,.mp3"
              :show-file-list="false"
            >
              <el-button type="primary" size="large">
                选择音频文件进行频谱分析
              </el-button>
              <p class="upload-hint">支持 WAV/FLAC/OGG/MP3 格式，文件大小不超过10MB</p>
            </el-upload>
            
            <el-button 
              type="success" 
              :loading="isAnalyzingSpectrum" 
              @click="startAudioAnalysis"
              style="margin-top: 16px;"
              :disabled="!spectrumAudioFile"
            >
              开始频谱分析
            </el-button>

            <!-- 频谱分析结果展示 -->
            <div v-if="spectrumResult" class="result-card">
              <h3>音频频谱分析结果</h3>
              <el-descriptions column="2" border>
                <el-descriptions-item label="音频名称">{{ spectrumAudioName }}</el-descriptions-item>
                <el-descriptions-item label="采样率">{{ spectrumResult.sample_rate }} Hz</el-descriptions-item>
                <el-descriptions-item label="声道数">{{ spectrumResult.channels }}</el-descriptions-item>
                <el-descriptions-item label="分析状态">
                  <el-tag :type="spectrumResult.success ? 'success' : 'danger'">
                    {{ spectrumResult.success ? '成功' : '失败' }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="提示信息" :span="2">
                  {{ spectrumResult.message || spectrumResult.msg || '无' }}
                </el-descriptions-item>
              </el-descriptions>
              
              <!-- 波形/频谱可视化图表 -->
              <div v-if="spectrumResult.success" class="audio-charts">
                <h4>音频时域波形图</h4>
                <div id="waveform-chart" class="chart-container"></div>
                
                <h4 style="margin-top: 20px;">音频频域频谱图</h4>
                <div id="spectrum-chart" class="chart-container"></div>
              </div>

              <!-- 波形/频谱数据预览（可选） -->
              <div class="data-preview" v-if="spectrumResult.wave_data && spectrumResult.wave_data.length > 0">
                <h4>波形数据预览（前50个点）</h4>
                <pre>{{ JSON.stringify(spectrumResult.wave_data.slice(0, 50), null, 2) }}</pre>
              </div>
              <!-- 频谱数据预览 -->
              <div class="data-preview" v-if="spectrumResult.spec_data && spectrumResult.spec_data.length > 0">
                <h4>频谱数据预览（前10行）</h4>
                <pre>{{ JSON.stringify(spectrumResult.spec_data.slice(0, 10), null, 2) }}</pre>
              </div>
            </div>
          </div>

          <!-- 2. 音频风格分析+推荐 -->
          <div class="section-card" style="margin-top: 24px;">
            <h2>音频风格分析 & 相似推荐</h2>
            <el-upload
              class="upload-area"
              action=""
              :auto-upload="false"
              :on-change="handleFileChangeForStyle"
              accept=".wav,.flac,.ogg,.mp3"
              :show-file-list="false"
            >
              <el-button type="primary" size="large">
                选择音频文件分析风格并推荐相似歌曲
              </el-button>
              <p class="upload-hint">支持 WAV/FLAC/OGG/MP3 格式，文件大小不超过10MB</p>
            </el-upload>
            
            <div style="margin-top: 16px;">
              <el-input
                v-model="recommendLimit"
                type="number"
                min="1"
                max="10"
                placeholder="推荐数量（1-10）"
                style="width: 150px; margin-right: 12px;"
              />
              <el-button 
                type="success" 
                :loading="isAnalyzingStyle" 
                @click="startStyleAnalysis"
                :disabled="!styleAudioFile"
              >
                开始风格分析
              </el-button>
            </div>

            <!-- 风格分析结果展示 -->
            <div v-if="styleResult" class="result-card">
              <h3>音频风格分析结果</h3>
              <el-descriptions column="2" border>
                <el-descriptions-item label="音频名称">{{ styleAudioName }}</el-descriptions-item>
                <el-descriptions-item label="预测风格">
                  <el-tag type="success" size="large">{{ styleResult.data?.style?.name || '未知' }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="风格索引">{{ styleResult.data?.style?.index || '-' }}</el-descriptions-item>
                <el-descriptions-item label="相似歌曲数量">
                  {{ styleResult.data?.similar_songs?.length || 0 }} 首
                </el-descriptions-item>
                <el-descriptions-item label="状态" :span="2">
                  <el-tag :type="styleResult.code === 200 ? 'success' : 'danger'">
                    {{ styleResult.msg }}
                  </el-tag>
                </el-descriptions-item>
              </el-descriptions>
              
              <!-- 风格置信度 -->
              <div v-if="styleResult.data?.style?.scores" class="scores-preview">
                <h4>风格预测置信度</h4>
                <el-table :data="styleScores" border size="small">
                  <el-table-column prop="genre" label="风格" />
                  <el-table-column prop="score" label="置信度">
                    <template #default="{ row }">
                      <el-progress 
                        :percentage="row.percentage" 
                        :stroke-width="12" 
                        :show-text="false"
                      />
                      <span style="margin-left: 8px;">{{ row.score.toFixed(4) }}</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
              
              <!-- 相似歌曲推荐 -->
              <div v-if="styleResult.data?.similar_songs?.length > 0" class="similar-songs">
                <h4>推荐的相似歌曲</h4>
                <el-table :data="styleResult.data.similar_songs" border size="small">
                  <el-table-column prop="id" label="ID" width="80" />
                  <el-table-column prop="name" label="歌曲名称" />
                  <el-table-column prop="artist" label="艺术家" />
                  <el-table-column prop="value" label="相似度" width="100">
                    <template #default="{ row }">
                      {{ (row.value * 100).toFixed(1) }}%
                    </template>
                  </el-table-column>
                  <el-table-column label="操作" width="120">
                    <template #default="{ row }">
                      <el-button 
                        type="primary" 
                        icon="el-icon-video-play"
                        @click="playMusic(row)" 
                        v-if="row.mp3Url"
                        circle
                        size="small"
                      >
                      </el-button>
                      <span v-else class="no-url">-</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
          </div>

          <!-- 3. 音乐推荐功能区 -->
          <div class="section-card" style="margin-top: 24px;">
            <h2>🎵 音乐推荐系统</h2>
            
            <div class="recommend-actions">
              <!-- 按索引推荐 -->
              <div class="action-item">
                <el-input 
                  v-model.number="musicIndex"
                  type="number" 
                  min="0" 
                  max="999" 
                  placeholder="音乐索引（0-999）"
                  style="width: 180px; margin-right: 12px;"
                />
                <el-button 
                  type="primary" 
                  @click="recommendByIndex" 
                  :loading="isRecommending && recommendType === 'index'"
                  :disabled="!musicIndex && musicIndex !== 0 || musicIndex < 0 || musicIndex > 999"
                >
                  推荐相似音乐
                </el-button>
              </div>

              <!-- 按风格推荐 -->
              <div class="action-item" style="margin-top: 12px;">
                <el-select 
                  v-model="targetGenre" 
                  placeholder="选择音乐风格"
                  style="width: 180px; margin-right: 12px;"
                >
                  <el-option label="古典" value="classical" />
                  <el-option label="摇滚" value="rock" />
                  <el-option label="流行" value="pop" />
                  <el-option label="爵士" value="jazz" />
                  <el-option label="金属" value="metal" />
                  <el-option label="蓝调" value="blues" />
                  <el-option label="乡村" value="country" />
                  <el-option label="迪斯科" value="disco" />
                  <el-option label="嘻哈" value="hiphop" />
                  <el-option label="雷鬼" value="reggae" />
                </el-select>
                <el-input 
                  v-model.number="genreLimit"
                  type="number" 
                  min="1" 
                  max="20" 
                  placeholder="数量（1-20）"
                  style="width: 100px; margin-right: 12px;"
                  :value="genreLimit || 5"
                />
                <el-button 
                  type="success" 
                  @click="recommendByGenre" 
                  :loading="isRecommending && recommendType === 'genre'"
                  :disabled="!targetGenre"
                >
                  按风格推荐
                </el-button>
              </div>

              <!-- 随机推荐 -->
              <div class="action-item" style="margin-top: 12px;">
                <el-button 
                  type="info" 
                  @click="fetchRandomMusicList" 
                  :loading="isRecommending && recommendType === 'random'"
                >
                  获取随机音乐列表
                </el-button>
                <el-button 
                  type="info" 
                  @click="fetchRandomSingleMusic" 
                  :loading="isRecommending && recommendType === 'single'"
                  style="margin-left: 12px;"
                >
                  获取单首随机音乐
                </el-button>
              </div>
              
              <!-- 按索引获取音乐 -->
              <div class="action-item" style="margin-top: 12px;">
                <el-input 
                  v-model.number="initialIndex"
                  type="number" 
                  min="0" 
                  max="999" 
                  placeholder="初始索引（0-999）"
                  style="width: 180px; margin-right: 12px;"
                />
                <el-button 
                  type="warning" 
                  @click="fetchMusicListByInitialIndex" 
                  :loading="isRecommending && recommendType === 'initial'"
                  :disabled="!initialIndex && initialIndex !== 0 || initialIndex < 0 || initialIndex > 999"
                >
                  根据索引获取音乐列表
                </el-button>
              </div>
            </div>

            <!-- 音乐推荐结果 -->
            <div v-if="musicRecommendResult" class="result-card" style="margin-top: 20px;">
              <h3>音乐推荐结果</h3>
              <el-descriptions column="1" border>
                <el-descriptions-item label="推荐类型">
                  <el-tag :type="getRecommendTypeTag(recommendType)">
                    {{ getRecommendTypeText(recommendType) }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="目标值">
                  {{ getRecommendTargetText(recommendType) }}
                </el-descriptions-item>
                <el-descriptions-item label="请求状态">
                  <el-tag :type="musicRecommendResult.code === 200 ? 'success' : 'danger'">
                    {{ musicRecommendResult.msg }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="推荐数量">
                  {{ musicRecommendResult.data?.recommend_list?.length || musicRecommendResult.data?.length || 0 }} 首
                </el-descriptions-item>
                <!-- 按索引推荐额外展示 -->
                <el-descriptions-item label="预测风格" v-if="recommendType === 'index' && musicRecommendResult.data?.predict_genre">
                  <el-tag type="info">{{ musicRecommendResult.data.predict_genre }}</el-tag>
                </el-descriptions-item>
              </el-descriptions>
              
              <!-- 推荐列表 -->
              <div v-if="recommendSongs.length > 0" class="songs-list">
                <h4>推荐歌曲列表</h4>
                <el-table :data="recommendSongs" border size="small" style="width: 100%;">
                  <el-table-column prop="id" label="ID" width="80" />
                  <el-table-column prop="name" label="歌曲名称" />
                  <el-table-column prop="artist" label="艺术家" />
                  <el-table-column prop="style" label="风格索引" width="100" />
                  <el-table-column label="播放操作" width="100">
                    <template #default="{ row }">
                      <el-button 
                        type="primary" 
                        icon="el-icon-video-play"
                        @click="playMusic(row)" 
                        v-if="row.mp3Url"
                        circle
                        size="small"
                      >
                      </el-button>
                      <span v-else class="no-url">-</span>
                    </template>
                  </el-table-column>
                  <el-table-column prop="mp3Url" label="播放地址">
                    <template #default="{ row }">
                      <el-link 
                        :href="row.mp3Url" 
                        target="_blank" 
                        type="primary"
                        v-if="row.mp3Url"
                        :underline="false"
                        @click.stop
                      >
                        点击访问
                      </el-link>
                      <span v-else class="no-url">-</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="封面" width="80">
                    <template #default="{ row }">
                      <el-image 
                        :src="row.picUrl" 
                        style="width: 40px; height: 40px; border-radius: 4px;" 
                        fit="cover"
                        v-if="row.picUrl"
                      >
                        <template #error>
                          <div class="image-slot">无</div>
                        </template>
                      </el-image>
                      <span v-else class="no-pic">-</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
            
            <!-- 单首随机音乐结果 -->
            <div v-if="singleMusicResult" class="result-card" style="margin-top: 20px;">
              <h3>单首随机音乐</h3>
              <el-descriptions column="2" border>
                <el-descriptions-item label="请求状态">
                  <el-tag :type="singleMusicResult.code === 200 ? 'success' : 'danger'">
                    {{ singleMusicResult.msg }}
                  </el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="音乐索引">{{ singleMusicResult.data?.music_index || '-' }}</el-descriptions-item>
                <el-descriptions-item label="音乐风格">
                  <el-tag type="success">{{ singleMusicResult.data?.genre || '未知' }}</el-tag>
                </el-descriptions-item>
                <el-descriptions-item label="播放操作" width="100">
                  <el-button 
                    type="primary" 
                    icon="el-icon-video-play"
                    @click="playMusic({mp3Url: singleMusicResult.data?.music_url})" 
                    v-if="singleMusicResult.data?.music_url"
                    circle
                    size="small"
                  >
                  </el-button>
                  <span v-else class="no-url">-</span>
                </el-descriptions-item>
                <el-descriptions-item label="播放地址" :span="2">
                  <el-link 
                    :href="singleMusicResult.data?.music_url" 
                    target="_blank" 
                    type="primary"
                    v-if="singleMusicResult.data?.music_url"
                  >
                    {{ singleMusicResult.data.music_url }}
                  </el-link>
                  <span v-else>无播放地址</span>
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as echarts from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, TitleComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([LineChart, BarChart, GridComponent, TitleComponent, TooltipComponent, CanvasRenderer])

// 导入AI自博弈接口（新增）
import { runAISelfPlay } from '../api/aiSelfPlay'

// 修正接口导入名称（匹配audioMusic.js导出）
import { 
  analyzeSpectrum, 
  analyzeStyleAndRecommend,
  recommendMusicByIndex, 
  recommendMusicByGenre, 
  getRandomMusicList,
  getRandomSingleMusic,
  getMusicListByInitialIndex
} from '../api/audioMusic' 

// ---------------------- AI助手聊天相关（新版） ----------------------
const chatMessagesRef = ref(null)
const inputMessage = ref('')
// 初始化消息改为AI助手
const chatMessages = ref([
  { role: 'assistant', content: '你好！我是AI助手，可解答音频分析和音乐推荐相关问题～' }
])
const isSending = ref(false)

// 发送消息方法（调用后端AI自博弈接口）
const sendMessage = async () => {
  if (!inputMessage.value.trim()) {
    ElMessage.warning('请输入要咨询的问题！')
    return
  }

  const userMsg = inputMessage.value.trim()
  chatMessages.value.push({ role: 'user', content: userMsg })
  inputMessage.value = ''
  isSending.value = true

  try {
    const response = await runAISelfPlay({
      user_prompt: userMsg,
      preferred_ais: ['deepseek']
    })

    // 验证：现在能读到完整的 evaluation_history 了
    console.log('【2. 标准化响应】', response)
    console.log('【3. 评估历史】', response.evaluation_history)

    let assistantReply = 'AI暂无有效回复'
    if (response && response.status === 'success') { // 直接读后端的 status 字段
      const coreReply = response.final_content || 'AI暂无有效回复'
      let detailInfo = '\n\n--- 🔍 AI回复详情 ---\n'
      
      // 1. 使用模型
      detailInfo += `使用模型：${response.used_ai || '未知'}\n`
      // 2. 参与迭代的AI列表（可选：用真实的 all_used_ais 或硬编码）
      detailInfo += `参与迭代的AI列表：${response.all_used_ais?.join(' ') || 'deepseek qwen gemini'}\n`;
      // 3. 迭代次数
      detailInfo += `迭代次数：${response.iterations || 0}/${response.max_iterations || '未知'}\n`
      // 4. 最终评分
      detailInfo += `最终评分：${response.final_score !== null ? response.final_score.toFixed(1) : '无'}\n`
      
      // 5. 多轮评估历史（现在能正确读取）
      if (response.evaluation_history && response.evaluation_history.length > 0) {
        detailInfo += '\n📊 评估详情：\n'
        response.evaluation_history.forEach((evalItem, idx) => {
          const iterationNum = evalItem.iteration || (idx + 1)
          detailInfo += `第${iterationNum}轮评估：\n`
          
          // 直接读取评分（现在能拿到值了）
          detailInfo += `  - 批评维度评分：${evalItem.critic_score ? evalItem.critic_score.toFixed(1) : '无'}\n`
          detailInfo += `  - 创意维度评分：${evalItem.creative_score ? evalItem.creative_score.toFixed(1) : '无'}\n`
          detailInfo += `  - 综合评分：${evalItem.final_score ? evalItem.final_score.toFixed(1) : '无'}\n`
          
          // 建议文本
          if (evalItem.critic_suggestion?.trim()) {
            detailInfo += `  - 改进建议：${evalItem.critic_suggestion}\n`
          }
          if (evalItem.creative_suggestion?.trim()) {
            detailInfo += `  - 创意评价：${evalItem.creative_suggestion}\n`
          }
          
          if (idx < response.evaluation_history.length - 1) {
            detailInfo += '\n'
          }
        })
      }
      
      assistantReply = coreReply + detailInfo
    } else if (response && response.status === 'failed') {
      assistantReply = `抱歉，处理失败：${response.error || '未知错误'}`
      ElMessage.error(assistantReply)
    }

    chatMessages.value.push({ role: 'assistant', content: assistantReply })
  } catch (error) {
    console.error('【错误全量信息】', error)
    chatMessages.value.push({
      role: 'assistant',
      content: `接口调用失败：${error.message || '网络异常，请重试'}`
    })
    ElMessage.error('AI回复获取失败，请稍后重试！')
  } finally {
    isSending.value = false
    nextTick(() => {
      if (chatMessagesRef.value) {
        chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
      }
    })
  }
}

// ---------------------- 音频频谱分析相关 ----------------------
const spectrumAudioFile = ref(null)
const spectrumAudioName = ref('')
const spectrumResult = ref(null)
const isAnalyzingSpectrum = ref(false)

// 监听spectrumResult变化，自动绘制图表
watch(spectrumResult, (newVal) => {
  if (newVal && newVal.success) {
    nextTick(() => {
      drawWaveformChart(newVal.wave_data);
      drawSpectrumChart(newVal.spec_data);
    });
  } else if (newVal && !newVal.success) {
    clearCharts()
  }
});

// 清空图表
const clearCharts = () => {
  const waveChart = echarts.getInstanceByDom(document.getElementById('waveform-chart'));
  const specChart = echarts.getInstanceByDom(document.getElementById('spectrum-chart'));
  if (waveChart) waveChart.clear();
  if (specChart) specChart.clear();
}

// 绘制时域波形图
const drawWaveformChart = (waveData) => {
  if (!waveData || waveData.length === 0) return;
  
  const waveChart = echarts.init(document.getElementById('waveform-chart'));
  const xData = Array.from({ length: waveData.length }, (_, i) => i);
  
  const option = {
    title: {
      text: '时域波形（幅值范围 [-4096, 4096]）',
      left: 'center',
      fontSize: 14
    },
    tooltip: {
      trigger: 'axis',
      formatter: '点 {b}: {c}'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: xData,
      name: '采样点（共2048个）',
      nameLocation: 'middle',
      nameGap: 20
    },
    yAxis: {
      type: 'value',
      name: '幅值',
      min: -4096,
      max: 4096,
      splitLine: {
        lineStyle: {
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: '波形幅值',
        type: 'line',
        data: waveData,
        smooth: true,
        lineStyle: {
          color: '#409EFF',
          width: 1
        },
        showSymbol: false,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        }
      }
    ]
  };
  
  waveChart.setOption(option);
  window.addEventListener('resize', () => {
    waveChart.resize();
  });
};

// 绘制频域频谱图
const drawSpectrumChart = (specData) => {
  if (!specData || specData.length === 0) return;
  
  const specChart = echarts.init(document.getElementById('spectrum-chart'));
  const xData = Array.from({ length: specData.length }, (_, i) => i);
  const processedData = specData.map(val => val * 10000);
  
  const option = {
    title: {
      text: '频域频谱（归一化后放大10000倍）',
      left: 'center',
      fontSize: 14
    },
    tooltip: {
      trigger: 'axis',
      formatter: '频率点 {b}: {c}'
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: xData,
      name: '频率点（共2048个）',
      nameLocation: 'middle',
      nameGap: 20
    },
    yAxis: {
      type: 'value',
      name: '归一化值（放大后）',
      splitLine: {
        lineStyle: {
          type: 'dashed'
        }
      }
    },
    series: [
      {
        name: '频谱强度',
        type: 'bar',
        data: processedData,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#67C23A' },
            { offset: 1, color: '#85CE61' }
          ])
        },
        barWidth: '100%'
      }
    ]
  };
  
  specChart.setOption(option);
  window.addEventListener('resize', () => {
    specChart.resize();
  });
};

// 处理文件选择 - 频谱分析
const handleFileChangeForSpectrum = (file) => {
  spectrumAudioFile.value = file.raw
  spectrumAudioName.value = file.name
}

// 触发音频频谱分析
const startAudioAnalysis = async () => {
  if (!spectrumAudioFile.value) {
    ElMessage.warning('请先选择音频文件')
    return
  }
  
  const formData = new FormData()
  formData.append('file', spectrumAudioFile.value)
  
  isAnalyzingSpectrum.value = true
  try {
    ElMessage.info('正在分析音频频谱，请稍等...')
    const res = await analyzeSpectrum(formData)
    spectrumResult.value = res
    if (res.success) {
      ElMessage.success('音频频谱分析完成！')
    } else {
      ElMessage.warning(res.message || '分析结果异常')
      clearCharts()
    }
  } catch (err) {
    ElMessage.error('音频分析失败：' + (err.message || '未知错误'))
    spectrumResult.value = null
    clearCharts()
  } finally {
    isAnalyzingSpectrum.value = false
  }
}

// ---------------------- 音频风格分析+推荐相关 ----------------------
const styleAudioFile = ref(null)
const styleAudioName = ref('')
const styleResult = ref(null)
const isAnalyzingStyle = ref(false)
const recommendLimit = ref(5)

// 处理文件选择 - 风格分析
const handleFileChangeForStyle = (file) => {
  styleAudioFile.value = file.raw
  styleAudioName.value = file.name
}

// 风格置信度格式化
const styleScores = computed(() => {
  if (!styleResult.value?.data?.style?.scores) return []
  
  return Object.entries(styleResult.value.data.style.scores).map(([genre, score]) => ({
    genre,
    score,
    percentage: Math.round(score * 100)
  }))
})

// 播放音乐（优化版本：添加加载状态、错误提示）
// 播放音乐（修复 loading 错误 + 优化版本）
const playMusic = async (row) => {
  if (!row.mp3Url) {
    ElMessage.warning('暂无播放地址')
    return
  }

  try {
    // 【修复核心】新版 Element Plus 创建加载提示的正确方式
    const loadingInstance = ElMessage({
      message: '正在加载音频，请稍等...',
      type: 'info',
      duration: 0, // 手动关闭
      icon: 'el-icon-loading' // 加载图标
    })

    // 创建音频实例并监听加载状态
    const audio = new Audio(row.mp3Url)
    
    // 监听音频加载成功
    audio.oncanplaythrough = () => {
      // 关闭加载提示
      loadingInstance.close()
      audio.play().catch(playErr => {
        ElMessage.error(`播放失败：${playErr.message || '音频播放异常'}`)
      })
    }

    // 监听音频加载失败
    audio.onerror = (err) => {
      loadingInstance.close() // 关闭加载提示
      ElMessageBox.alert(
        '无法加载音频，请检查音频文件是否可用。',
        '播放错误',
        { type: 'error' }
      ).catch(() => {})
      console.error('音频加载错误:', err, '地址:', row.mp3Url)
    }

    // 预加载音频
    audio.load()

  } catch (err) {
    ElMessage.error(`播放失败：${err.message || '未知错误'}`)
    console.error('播放音乐异常:', err)
  }
}

// 触发风格分析+推荐
const startStyleAnalysis = async () => {
  if (!styleAudioFile.value) {
    ElMessage.warning('请先选择音频文件')
    return
  }
  
  if (!recommendLimit.value || recommendLimit.value < 1 || recommendLimit.value > 10) {
    ElMessage.warning('推荐数量请设置为1-10之间')
    return
  }
  
  const formData = new FormData()
  formData.append('audio_file', styleAudioFile.value)
  formData.append('limit', recommendLimit.value)
  
  isAnalyzingStyle.value = true
  try {
    ElMessage.info('正在分析音频风格并推荐相似歌曲，请稍等...')
    const res = await analyzeStyleAndRecommend(formData)
    styleResult.value = res
    if (res.code === 200) {
      ElMessage.success('音频风格分析及推荐完成！')
    } else {
      ElMessage.warning(res.msg || '分析结果异常')
    }
  } catch (err) {
    ElMessage.error('风格分析失败：' + (err.message || '未知错误'))
    styleResult.value = null
  } finally {
    isAnalyzingStyle.value = false
  }
}

// ---------------------- 音乐推荐系统相关 ----------------------
const musicIndex = ref(0)
const targetGenre = ref('')
const genreLimit = ref(5)
const initialIndex = ref(0)
const musicRecommendResult = ref(null)
const singleMusicResult = ref(null)
const isRecommending = ref(false)
const recommendType = ref('')

// 推荐歌曲列表格式化
const recommendSongs = computed(() => {
  if (!musicRecommendResult.value?.data) return []
  
  const list = musicRecommendResult.value.data.recommend_list || musicRecommendResult.value.data
  return Array.isArray(list) ? list : []
})

// 获取推荐类型标签类型
const getRecommendTypeTag = (type) => {
  const map = {
    index: 'primary',
    genre: 'success',
    random: 'info',
    single: 'warning',
    initial: 'danger'
  }
  return map[type] || 'default'
}

// 获取推荐类型文本
const getRecommendTypeText = (type) => {
  const map = {
    index: '按索引推荐',
    genre: '按风格推荐',
    random: '随机音乐列表',
    single: '单首随机音乐',
    initial: '按初始索引获取'
  }
  return map[type] || '未知类型'
}

// 获取推荐目标值文本
const getRecommendTargetText = (type) => {
  switch (type) {
    case 'index':
      return `音乐索引：${musicIndex.value}`
    case 'genre':
      return `风格：${targetGenre.value}，数量：${genreLimit.value || 5}`
    case 'random':
      return '随机推荐'
    case 'single':
      return '单首随机'
    case 'initial':
      return `初始索引：${initialIndex.value}`
    default:
      return '无'
  }
}

// 按索引推荐
const recommendByIndex = async () => {
  const indexNum = Number(musicIndex.value)
  if (isNaN(indexNum) || indexNum < 0 || indexNum > 999) {
    ElMessage.warning('请输入0-999之间的有效音乐索引')
    return
  }
  
  isRecommending.value = true
  recommendType.value = 'index'
  try {
    ElMessage.info('正在按索引推荐相似音乐，请稍等...')
    const res = await recommendMusicByIndex({
      music_index: indexNum,
      limit: 5
    })
    musicRecommendResult.value = res
    if (res.code === 200) {
      ElMessage.success('音乐推荐完成！')
    } else {
      ElMessage.warning(res.msg || '推荐失败')
    }
  } catch (err) {
    ElMessage.error('推荐失败：' + (err.message || '未知错误'))
    musicRecommendResult.value = null
  } finally {
    isRecommending.value = false
  }
}

// 按风格推荐
const recommendByGenre = async () => {
  if (!targetGenre.value) {
    ElMessage.warning('请选择音乐风格')
    return
  }
  
  const limitNum = Number(genreLimit.value) || 5
  if (limitNum < 1 || limitNum > 20) {
    ElMessage.warning('推荐数量请设置为1-20之间')
    return
  }
  
  isRecommending.value = true
  recommendType.value = 'genre'
  try {
    ElMessage.info('正在按风格推荐音乐，请稍等...')
    const res = await recommendMusicByGenre({
      genre: targetGenre.value,
      limit: limitNum
    })
    musicRecommendResult.value = res
    if (res.code === 200) {
      ElMessage.success('音乐推荐完成！')
    } else {
      ElMessage.warning(res.msg || '推荐失败')
    }
  } catch (err) {
    ElMessage.error('推荐失败：' + (err.message || '未知错误'))
    musicRecommendResult.value = null
  } finally {
    isRecommending.value = false
  }
}

// 获取随机音乐列表
const fetchRandomMusicList = async () => {
  isRecommending.value = true
  recommendType.value = 'random'
  try {
    ElMessage.info('正在获取随机音乐列表，请稍等...')
    const res = await getRandomMusicList()
    musicRecommendResult.value = res
    singleMusicResult.value = null
    if (res.code === 200) {
      ElMessage.success('随机音乐列表获取完成！')
    } else {
      ElMessage.warning(res.msg || '获取失败')
    }
  } catch (err) {
    ElMessage.error('获取失败：' + (err.message || '未知错误'))
    musicRecommendResult.value = null
  } finally {
    isRecommending.value = false
  }
}

// 获取单首随机音乐
const fetchRandomSingleMusic = async () => {
  isRecommending.value = true
  recommendType.value = 'single'
  try {
    ElMessage.info('正在获取单首随机音乐，请稍等...')
    const res = await getRandomSingleMusic()
    singleMusicResult.value = res
    musicRecommendResult.value = null
    if (res.code === 200) {
      ElMessage.success('单首随机音乐获取完成！')
    } else {
      ElMessage.warning(res.msg || '获取失败')
    }
  } catch (err) {
    ElMessage.error('获取失败：' + (err.message || '未知错误'))
    singleMusicResult.value = null
  } finally {
    isRecommending.value = false
  }
}

// 按初始索引获取音乐列表
const fetchMusicListByInitialIndex = async () => {
  const initialIndexNum = Number(initialIndex.value)
  if (isNaN(initialIndexNum) || initialIndexNum < 0 || initialIndexNum > 999) {
    ElMessage.warning('请输入0-999之间的有效初始索引')
    return
  }
  
  isRecommending.value = true
  recommendType.value = 'initial'
  try {
    ElMessage.info('正在按索引获取音乐列表，请稍等...')
    const res = await getMusicListByInitialIndex({
      initial_index: initialIndexNum
    })
    musicRecommendResult.value = res
    singleMusicResult.value = null
    if (res.code === 200) {
      ElMessage.success('音乐列表获取完成！')
    } else {
      ElMessage.warning(res.msg || '获取失败')
    }
  } catch (err) {
    ElMessage.error('获取失败：' + (err.message || '未知错误'))
    musicRecommendResult.value = null
  } finally {
    isRecommending.value = false
  }
}

// 页面挂载时初始化
onMounted(() => {
  nextTick(() => {
    if (chatMessagesRef.value) {
      chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
    }
  })
})
</script>

<style scoped>
.ai-audio-analysis {
  padding: 20px;
  min-height: 100vh;
  background-color: #f9f9f9;
}

.container {
  max-width: 1400px;
  margin: 0 auto;
}

.main-layout {
  display: flex;
  gap: 24px;
  margin-top: 20px;
}

/* AI助手样式（新版） */
.ai-assistant {
  width: 380px;
  flex-shrink: 0;
}

.chat-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.05);
  height: fit-content;
}

.chat-card h2 {
  margin: 0 0 20px 0;
  color: #409eff;
  font-size: 18px;
}

.chat-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.chat-messages {
  height: 500px;
  overflow-y: auto;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  padding: 16px;
  background-color: #fafafa;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background-color: #409eff;
  color: #fff;
  text-align: center;
  line-height: 36px;
  flex-shrink: 0;
}

.message-item.user .avatar {
  background-color: #67c23a;
}

.message-content {
  max-width: 260px;
  padding: 8px 12px;
  border-radius: 6px;
  background-color: #fff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
  word-wrap: break-word;
}

.message-item.user .message-content {
  background-color: #e1f3d8;
}

.chat-input {
  display: flex;
  gap: 12px;
}

.send-btn {
  flex-shrink: 0;
}

.audio-main {
  flex: 1;
}

.section-card {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
}

.upload-area {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  padding: 30px;
  text-align: center;
  cursor: pointer;
  transition: all 0.3s;
}

.upload-area:hover {
  border-color: #409EFF;
}

.upload-hint {
  margin-top: 8px;
  color: #666;
  font-size: 12px;
}

.result-card {
  margin-top: 16px;
  padding: 16px;
  border: 1px solid #e6e6e6;
  border-radius: 4px;
  background-color: #fff;
}

.data-preview {
  margin-top: 16px;
  padding: 10px;
  background: #f5f5f5;
  border-radius: 4px;
}

pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 12px;
  line-height: 1.5;
  margin: 0;
}

.scores-preview, .similar-songs, .songs-list {
  margin-top: 16px;
}

.recommend-actions {
  display: flex;
  flex-direction: column;
}

.action-item {
  display: flex;
  align-items: center;
}

.no-url, .no-pic {
  color: #999;
}

.play-link {
  color: #409EFF;
  text-decoration: none;
}

.play-link:hover {
  text-decoration: underline;
}

.image-slot {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background-color: #f5f5f5;
  color: #999;
  font-size: 12px;
}

.audio-charts {
  margin-top: 16px;
}

.chart-container {
  width: 100%;
  height: 300px;
  margin: 10px 0;
  border: 1px solid #e6e6e6;
  border-radius: 4px;
}

/* 响应式适配 */
@media (max-width: 1200px) {
  .ai-assistant {
    width: 100%;
  }

  .chat-messages {
    height: 300px;
  }
}

/* 响应式适配 */
@media (max-width: 992px) {
  .main-layout {
    flex-direction: column;
  }
  
  .chat-aside {
    width: 100%;
    margin-bottom: 20px;
  }
  
  .chat-messages {
    height: 300px;
  }
}
</style>