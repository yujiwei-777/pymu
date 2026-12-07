<template>
  <!-- 音频分离页面核心布局 -->
  <div class="audio-separate-page container">
    <div class="page-header">
      <h1>音频分离</h1>
      <p>上传音频文件，分离人声与伴奏</p>
    </div>

    <!-- 上传区域 -->
    <div class="upload-section">
      <el-upload
        class="upload-demo"
        drag
        :http-request="customUpload"
        :auto-upload="true"
        accept=".mp3,.wav,.flac,.m4a,.ogg,.wma"
        :limit="1"
        :disabled="isSeparating"
        :file-list="fileList"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">
          拖放音频文件到此处，或<em>点击上传</em>
        </div>
        <div class="el-upload__tip" slot="tip">
          仅支持 mp3、wav、flac、m4a、ogg、wma 格式，文件大小不超过 50MB
        </div>
      </el-upload>

      <!-- 分离进度展示 -->
      <div v-if="isSeparating" class="separate-progress">
        <el-progress v-if="queuePosition === null" :percentage="separateProgress" status="active" />
        <p class="progress-text" role="status">
          {{ queuePosition === null ? separateLog : '排队位置：' + queuePosition }}
        </p>
      </div>
      <el-button v-if="retryJobId && !isSeparating" type="primary" @click="retrySeparation">
        重试分离
      </el-button>

      <!-- 新增：获取链接加载状态提示 -->
      <div v-if="isFetchingLinks" class="fetching-links">
        <el-icon><Loading /></el-icon>
        <span>正在获取分离结果链接...（可能需要几秒，请稍等）</span>
      </div>
    </div>

    <!-- 分离结果展示 -->
    <div class="result-section" v-if="separateResult?.length">
      <h3>分离结果</h3>
      <div class="track-list">
        <div class="track-item" v-for="(track, key) in separateResult" :key="key">
          <span>{{ track.name }}</span>
          <!-- 音频播放控件（优化样式） -->
          <audio controls class="audio-player" :src="track.url">
            您的浏览器不支持音频播放
          </audio>
          <el-button link @click="playTrack(track.url)">播放</el-button>
          <el-button link @click="downloadTrack(track.url)">下载</el-button>
        </div>
      </div>
    </div>

    <!-- 新增：无结果提示 -->
    <div class="no-result" v-if="!isSeparating && !isFetchingLinks && separateResult.length === 0 && fileList.length === 0">
      <p>暂无分离结果，请先上传音频文件并完成分离</p>
    </div>
  </div>
</template>

<script setup>
// 1. 导入必需模块
import { ref, onUnmounted } from 'vue'
import { ElMessage, ElLoading } from 'element-plus'
import { UploadFilled, Loading } from '@element-plus/icons-vue'

// 2. 导入接口函数（已适配新的响应格式）
import { 
  uploadAudioFile, 
  runAudioSeparate, 
  getAudioSeparateStatus, 
  getAudioDownloadLinks,
  validateAudioFile,
  processAudioPlayLink,
  validateAudioLink
} from '../api/audioSeparate' 

// 响应式数据
const separateResult = ref([])
const isSeparating = ref(false)
const isFetchingLinks = ref(false) // 新增：获取链接加载状态
const separateProgress = ref(0)
const queuePosition = ref(null)
const retryJobId = ref(null)
const separateLog = ref('准备分离...')
const fileList = ref([])
let pollTimer = null
let loadingInstance = null // 全局加载实例

// 自定义上传逻辑（优化错误处理）
const customUpload = async (options) => {
  console.log('上传触发，完整文件对象：', options.file)
  
  // 兼容 Element Plus 文件对象结构
  const file = options.file.raw || options.file;
  
  // 第一步：校验文件格式
  const validateResult = validateAudioFile(file);
  if (!validateResult.valid) {
    ElMessage.error(validateResult.message);
    options.onError(new Error(validateResult.message));
    return;
  }

  // 第二步：校验文件大小（50MB）
  const maxSize = 50 * 1024 * 1024;
  if (file.size > maxSize) {
    ElMessage.error('文件大小超过 50MB 限制，请压缩后重试！');
    options.onError(new Error('文件过大'));
    return;
  }

  // 显示全局加载
  loadingInstance = ElLoading.service({
    lock: true,
    text: '正在上传并启动分离任务...',
    background: 'rgba(0, 0, 0, 0.7)'
  });

  try {
    // 构建 FormData
    const formData = new FormData();
    formData.append('audio', file, file.name); // 显式指定文件名
    

    // 上传文件（适配后端响应格式）
    separateLog.value = '正在上传音频文件...';
    const uploadRes = await uploadAudioFile(formData);
    console.log('上传接口返回：', uploadRes);
    
    if (!uploadRes.success) {
      const errorMsg = uploadRes.message || '文件上传失败';
      throw new Error(errorMsg);
    }
    
    ElMessage.success('音频文件上传成功！');
    fileList.value = []; // 清空文件列表

    // 启动分离任务
    separateLog.value = '启动音频分离任务...';
    const jobId = uploadRes.data.job_id;
    retryJobId.value = null;
    separateResult.value = [];
    const runRes = await runAudioSeparate(jobId);
    console.log('分离任务启动返回：', runRes);
    
    if (!runRes.success) {
      const errorMsg = runRes.message || '分离任务启动失败';
      throw new Error(errorMsg);
    }

    // 开始轮询分离状态
    isSeparating.value = true;
    separateProgress.value = 0;
    queuePosition.value = runRes.data.queue_position ?? null;
    startPollingStatus(jobId);

    // 通知 el-upload 上传成功
    options.onSuccess();

  } catch (err) {
    console.error('上传/分离流程出错：', err);
    ElMessage.error(err.message || '操作失败');
    options.onError(err);
    isSeparating.value = false;
    stopPolling();
  } finally {
    // 关闭全局加载
    if (loadingInstance) {
      loadingInstance.close();
    }
  }
}

let pollController;

function stopPolling() {
  clearTimeout(pollTimer);
  pollController?.abort();
}

async function retrySeparation() {
  const jobId = retryJobId.value
  if (!jobId || isSeparating.value) return
  isSeparating.value = true
  const result = await runAudioSeparate(jobId, { retry: true })
  if (!result.success) {
    isSeparating.value = false
    if (result.data?.code === 404 || result.data?.code === 409) retryJobId.value = null
    ElMessage.error(result.message)
    return
  }
  retryJobId.value = null
  separateProgress.value = 0
  separateLog.value = result.message
  queuePosition.value = result.data.queue_position ?? null
  startPollingStatus(jobId)
}

function startPollingStatus(jobId) {
  stopPolling();
  const controller = new AbortController();
  pollController = controller;

  const poll = async () => {
    try {
      const result = await getAudioSeparateStatus(jobId, controller.signal);
      if (controller.signal.aborted) return;
      const status = result.data?.status;
      queuePosition.value = result.data?.queue_position ?? null;
      if (status === 'failed' && result.data?.can_retry) retryJobId.value = jobId;
      if (!result.success || status === 'failed' || status === 'idle') {
        throw new Error(result.message || '分离任务已结束');
      }

      separateProgress.value = result.data.progress;
      separateLog.value = result.message;
      if (status === 'finished') {
        await getDownloadLinks(jobId);
        isSeparating.value = false;
        return;
      }
      pollTimer = setTimeout(poll, 1000);
    } catch (error) {
      if (controller.signal.aborted) return;
      isSeparating.value = false;
      ElMessage.error(error.message || '获取分离状态失败');
    }
  };

  pollTimer = setTimeout(poll, 1000);
}

const getDownloadLinks = async (jobId) => {
  isFetchingLinks.value = true;
  try {
    const downloadRes = await getAudioDownloadLinks(jobId);
    if (!downloadRes.success) {
      const errorMsg = downloadRes.message || '获取下载链接失败';
      throw new Error(errorMsg);
    }

    const downloadData = downloadRes.data || {};
    const files = downloadData.files || [];
    const fileLinks = downloadData.file_links || [];
    
    // 构建轨道数据（优化：去重 + 排序）
    const trackMap = new Map(); // 去重
    files.forEach((fileName, index) => {
      const rawUrl = fileLinks[index] || '';
      const processedUrl = processAudioPlayLink(rawUrl);
      const linkValidate = validateAudioLink(processedUrl);
      
      if (linkValidate.valid && !trackMap.has(fileName)) {
        trackMap.set(fileName, {
          name: fileName,
          url: processedUrl
        });
      } else if (!linkValidate.valid) {
        console.error(`文件${fileName}链接无效：`, linkValidate.message);
      }
    });

    // 转换为数组并排序
    separateResult.value = Array.from(trackMap.values()).sort((a, b) => {
      // 按文件名排序：vocals在前，instrum在后
      if (a.name.includes('vocals')) return -1;
      if (a.name.includes('instrum')) return 1;
      return a.name.localeCompare(b.name);
    });

    // 兜底提示
    if (separateResult.value.length === 0) {
      ElMessage.warning('未获取到有效音频链接，请检查后端分离结果或输出目录');
    }

  } catch (err) {
    console.error('获取下载链接出错：', err);
    ElMessage.error(`获取分离结果失败：${err.message}，请手动刷新页面重试`);
    separateResult.value = [];
  } finally {
    isFetchingLinks.value = false; // 关闭加载状态
  }
}

// 播放轨道（优化：兼容移动端播放）
const playTrack = (url) => {
  const validateRes = validateAudioLink(url);
  if (!validateRes.valid) {
    ElMessage.warning(validateRes.message);
    return;
  }

  try {
    // 停止所有音频
    document.querySelectorAll('audio').forEach(audio => {
      audio.pause();
      audio.currentTime = 0;
    });
    
    const audio = new Audio(url);
    // 移动端兼容：添加preload
    audio.preload = 'metadata';
    audio.play().then(() => {
      ElMessage.success('开始播放音频');
    }).catch(err => {
      console.error('播放音频出错：', err);
      // 更友好的错误提示
      if (err.name === 'NotAllowedError') {
        ElMessage.warning('温馨提示：浏览器禁止自动播放，请点击音频控件的播放按钮手动播放');
      } else if (err.name === 'NotFoundError') {
        ElMessage.error('播放失败：音频文件不存在，请检查后端是否生成了文件');
      } else if (err.name === 'AbortError') {
        ElMessage.error('播放失败：音频请求被中断，请重试');
      } else {
        ElMessage.error(`播放失败：${err.message}`);
      }
    });
  } catch (err) {
    console.error('创建音频对象出错：', err);
    ElMessage.error(`播放异常：${err.message}`);
  }
}

// 下载轨道（优化：添加加载提示 + 错误兜底）
const downloadTrack = async (url) => {
  const validateRes = validateAudioLink(url);
  if (!validateRes.valid) {
    ElMessage.warning(validateRes.message);
    return;
  }

  // 显示下载加载
  const downloadLoading = ElLoading.service({
    lock: true,
    text: '正在准备下载文件...',
    background: 'rgba(0, 0, 0, 0.7)'
  });

  try {
    // 优化：添加超时控制（10秒）
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 10000);
    
    const response = await fetch(url, {
      signal: controller.signal,
      headers: {
        'Accept': 'audio/*'
      }
    });
    
    clearTimeout(timeoutId);

    if (!response.ok) {
      throw new Error(`请求失败 [${response.status}]：${response.statusText}`);
    }
    
    const blob = await response.blob();
    // 优化：从Content-Disposition获取文件名（优先级更高）
    const contentDisposition = response.headers.get('Content-Disposition');
    let fileName = 'audio-file';
    
    if (contentDisposition) {
      const match = contentDisposition.match(/filename="?([^";]+)"?/);
      if (match && match[1]) {
        fileName = match[1];
      }
    } else {
      // 降级：从URL提取
      fileName = url.split('/').pop().split('?')[0] || `audio-${Date.now()}`;
    }

    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = blobUrl;
    a.download = decodeURIComponent(fileName);
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    
    // 清理资源
    setTimeout(() => {
      URL.revokeObjectURL(blobUrl);
      document.body.removeChild(a);
    }, 1000);
    
    ElMessage.success(`✅ 开始下载：${fileName}`);

  } catch (err) {
    console.error('下载音频出错：', err);
    // 细化错误提示
    if (err.name === 'AbortError') {
      ElMessage.error('下载失败：请求超时（10秒），请检查网络或文件大小');
    } else if (err.message.includes('CORS') || err.message.includes('跨域')) {
      ElMessage.error('下载失败：跨域限制，请联系后端配置CORS头');
    } else {
      // 降级方案
      try {
        ElMessage.warning('尝试通过新标签页下载...');
        window.open(url, '_blank');
      } catch (e) {
        ElMessage.error(`❌ 下载失败：${err.message}，请手动复制链接在新标签页打开`);
        // 复制链接到剪贴板
        navigator.clipboard.writeText(url).then(() => {
          ElMessage.success('✅ 音频链接已复制到剪贴板');
        }).catch(() => {
          ElMessage.info(`链接：${url}`);
        });
      }
    }
  } finally {
    // 关闭下载加载
    downloadLoading.close();
  }
}

// 页面卸载清理（完整）
onUnmounted(() => {
  stopPolling();
  // 停止所有音频
  document.querySelectorAll('audio').forEach(audio => {
    audio.pause();
    audio.currentTime = 0;
  });
  // 关闭加载实例
  if (loadingInstance) {
    loadingInstance.close();
  }
})
</script>

<style scoped>
.audio-separate-page {
  padding: 40px 0;
  max-width: 1200px;
  margin: 0 auto;
  background: #111;
  min-height: 100vh;
  color: #fff;
}

.page-header {
  margin-bottom: 40px;
  text-align: center;
}

.page-header h1 {
  font-size: 32px;
  color: #fff;
  margin-bottom: 8px;
}

.page-header p {
  color: #999;
  font-size: 16px;
}

.upload-section {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 16px;
  padding: 60px 20px;
  text-align: center;
  margin-bottom: 40px;
  border: 1px dashed rgba(16, 192, 181, 0.3);
}

/* 新增：获取链接加载状态样式 */
.fetching-links {
  margin-top: 20px;
  color: #999;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 14px;
}

.separate-progress {
  margin-top: 20px;
  width: 80%;
  margin-left: auto;
  margin-right: auto;
  min-height: 80px;
}

.progress-text {
  color: #999;
  font-size: 14px;
  margin-top: 8px;
}

.result-section {
  background: rgba(255, 255, 255, 0.03);
  border-radius: 16px;
  padding: 20px;
}

/* 新增：无结果提示样式 */
.no-result {
  text-align: center;
  color: #999;
  padding: 40px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 16px;
}

.track-list {
  display: grid;
  gap: 12px;
  margin-top: 16px;
}

.track-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 8px;
  color: #fff;
  flex-wrap: wrap; /* 适配移动端 */
  gap: 10px;
}

/* 优化：音频播放器样式 */
.audio-player {
  flex: 1;
  max-width: 300px;
  outline: none;
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
  padding: 4px;
}

.track-item span {
  flex: 1;
  text-align: left;
  min-width: 120px; /* 移动端最小宽度 */
}

/* 适配移动端 */
@media (max-width: 768px) {
  .upload-section {
    padding: 30px 10px;
  }
  
  .separate-progress {
    width: 95%;
  }
  
  .audio-player {
    max-width: 100%;
    width: 100%;
  }
  
  .track-item {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .track-item span {
    width: 100%;
    margin-bottom: 8px;
  }
}
</style>
