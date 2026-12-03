<template>
  <div v-if="loading" class="container"><el-skeleton :rows="8" animated /></div>
  <div v-else-if="!item" class="container"><el-empty description="未找到该音乐" /></div>
  <div v-else class="detail">
    <div class="head card">
      <div class="cover">
        <img :src="cover" :alt="item.name" />
        <!-- 封面悬浮播放按钮（始终显示） -->
        <div class="play-overlay">
          <el-button 
            icon="el-icon-video-play" 
            type="primary" 
            circle 
            size="large"
            @click="playMusic"
          ></el-button>
        </div>
      </div>
      <div class="meta">
        <p class="eyebrow">Featured Track</p>
        <h1>{{ item.name }}</h1>
        <div class="row">
          <span class="tag">{{ item.category_name || '未分类' }}</span>
          <span class="stat">播放 {{ item.view_count }}</span>
          <span class="stat">点赞 {{ item.like_count }}</span>
          <span class="stat">收藏 {{ item.collect_count }}</span>
        </div>
        <div class="row">
          <!-- 播放按钮（始终显示） -->
          <el-button 
            icon="el-icon-play" 
            type="success"
            @click="playMusic"
            style="margin-right: 8px;"
          >
            播放音乐
          </el-button>
          <el-button :type="item.is_liked ? 'success':'primary'" @click="toggleLike" :loading="op.like" :disabled="!authed">{{ item.is_liked ? '已点赞' : '点赞' }}</el-button>
          <el-button :type="item.is_collected ? 'warning':'info'" @click="toggleCollect" :loading="op.collect" :disabled="!authed">{{ item.is_collected ? '已收藏' : '收藏' }}</el-button>
          <div style="display:flex;align-items:center;gap:8px;">
            <span>我的评分:</span>
            <el-rate v-model="myRating" @change="onRate" :disabled="!authed" />
            <span class="muted">平均: {{ Number(item.avg_rating || 0).toFixed(1) }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="content card">
      <div class="content-title">音乐详情</div>
      <div class="content-body" v-html="DOMPurify.sanitize(item.detail || '', { USE_PROFILES: { html: true } })"></div>
    </div>

    <section class="section">
      <h3>相似音乐</h3>
      <div class="grid">
        <movie-card v-for="m in similar" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
      </div>
    </section>

    <comment-list :item-id="id" />
    
    <!-- 移除本地audio标签 → 改用全局PlayerBar组件播放 -->
  </div>
</template>

<script setup>
import DOMPurify from 'dompurify'
import { onMounted, ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { assetUrl } from '../api/http'
import { 
  getItemDetail, 
  likeItem, 
  unlikeItem, 
  collectItem, 
  uncollectItem, 
  rateItem, 
  viewItem,
  getItemAttachmentPath
} from '../api/items'
import { getItemBased } from '../api/recommend'
import MovieCard from '../components/movie-card.vue'
import CommentList from '../components/comment-list.vue'
import { useUserStore } from '../store/user'
// 引入全局音频状态
import { useAudioStore } from '../store/audio'

const route = useRoute()
const id = computed(() => route.params.id)

const item = ref(null)
const similar = ref([])
const loading = ref(true)
const myRating = ref(0)
const op = ref({ like: false, collect: false, rate: false })
const user = useUserStore()
const authed = computed(() => user.isAuthed)

// 新增：全局音频状态实例
const audioStore = useAudioStore()

// 存储音乐文件路径
const musicFilePath = ref('')

// 封面图地址
const cover = computed(() => assetUrl(item.value?.cover_image || ''))

// 音乐文件完整播放地址
const musicUrl = computed(() => {
  if (musicFilePath.value) {
    return assetUrl(musicFilePath.value)
  }
  return ''
})

// 获取音乐附件路径
async function getMusicAttachmentPath() {
  try {
    const res = await getItemAttachmentPath(id.value)
    musicFilePath.value = res.data.file_path || ''
  } catch (err) {
    console.error('获取附件路径失败：', err.response?.data?.message || err.message)
    musicFilePath.value = ''
    ElMessage.warning('获取音乐文件失败，无法播放')
  }
}

async function load() {
  loading.value = true
  try {
    // 1. 获取物品基础信息
    const { data } = await getItemDetail(id.value)
    item.value = data
    myRating.value = data?.user_rating || 0
    
    // 2. 记录浏览量
    viewItem(id.value)
    
    // 3. 获取相似音乐
    const s = await getItemBased(id.value)
    similar.value = s.data?.recommendations || []
    
    // 4. 获取音乐附件路径
    await getMusicAttachmentPath()
  } catch (err) {
    console.error('加载数据失败：', err)
    ElMessage.error('加载失败，请刷新重试')
  } finally {
    loading.value = false
  }
}

// 播放音乐 → 同步到全局音频播放器
function playMusic() {
  // 无音频文件时给出提示
  if (!musicFilePath.value) {
    ElMessage.warning('暂无可用的音频文件！')
    return
  }

  // 组装歌曲信息 → 新增 cover 字段
  const songInfo = {
    title: item.value.name || '未知歌曲',
    artist: item.value.artist || '未知歌手',
    album: item.value.album || '未知专辑',
    cover: cover.value // 新增：传递封面图片链接（复用已有的cover计算属性）
  }

  // 更新全局音频状态（核心：触发全局播放器加载并播放）
  audioStore.updatePlayAudio(musicUrl.value, songInfo)
  
  // 提示播放成功（可选）
  ElMessage.success(`开始播放：${songInfo.title}`)
}

async function toggleLike() {
  if (!item.value || !authed.value) return
  op.value.like = true
  try {
    if (item.value.is_liked) { 
      await unlikeItem(id.value)
      item.value.is_liked = false
      item.value.like_count = (item.value.like_count||1) - 1 
    } else { 
      await likeItem(id.value)
      item.value.is_liked = true
      item.value.like_count = (item.value.like_count||0) + 1 
    }
  } finally { 
    op.value.like = false 
  }
}

async function toggleCollect() {
  if (!item.value || !authed.value) return
  op.value.collect = true
  try {
    if (item.value.is_collected) { 
      await uncollectItem(id.value)
      item.value.is_collected = false
      item.value.collect_count = (item.value.collect_count||1) - 1 
    } else { 
      await collectItem(id.value)
      item.value.is_collected = true
      item.value.collect_count = (item.value.collect_count||0) + 1 
    }
  } finally { 
    op.value.collect = false 
  }
}

async function onRate(v) {
  if (!authed.value) return
  op.value.rate = true
  try {
    const { data } = await rateItem(id.value, v)
    item.value.avg_rating = data?.avg_rating || item.value.avg_rating
  } finally { 
    op.value.rate = false 
  }
}

onMounted(load)
watch(id, load)
</script>

<style scoped>
.detail { display: grid; gap: 16px; }
.head { display:grid; grid-template-columns: 360px 1fr; gap: 18px; padding: 16px; background: radial-gradient(520px 260px at 14% 10%, rgba(16, 192, 181, 0.12), transparent 60%), rgba(14, 22, 38, 0.9); }
.cover { 
  position: relative; 
  border-radius: 16px;
  overflow: hidden;
}
/* 播放按钮悬浮层样式（始终显示，hover增强效果） */
.play-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0,0,0,0.2); /* 基础半透明背景（始终显示） */
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 1; /* 始终显示，移除原有0的默认值 */
  transition: all 0.3s ease;
  cursor: pointer;
}
.cover:hover .play-overlay {
  background: rgba(0,0,0,0.4); /* hover时加深背景 */
}
.cover::after {
  content: '';
  position: absolute;
  inset: 10px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.08);
  pointer-events: none;
}
.cover img { width: 100%; height: 100%; object-fit: cover; border-radius: 16px; box-shadow: 0 18px 30px rgba(0, 0, 0, 0.32); }
.eyebrow { margin: 0; text-transform: uppercase; letter-spacing: 1.8px; color: var(--theme-muted); font-size: 12px; }
.row { display:flex; gap: 12px; align-items:center; color: var(--theme-muted); margin: 10px 0; flex-wrap: wrap; }
.tag { background: rgba(16, 192, 181, 0.14); color: #8ff4ec; border-radius: 999px; padding: 4px 12px; font-weight: 800; border: 1px solid rgba(16, 192, 181, 0.26); }
.content { padding: 18px; }
.content-title { font-weight: 800; margin-bottom: 10px; letter-spacing: 0.3px; }
.content-body { color: var(--theme-text); line-height: 1.8; }
.muted { color: var(--theme-muted) }
.grid { display:grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
@media (max-width: 1024px) { .head { grid-template-columns: 1fr; } }
</style>