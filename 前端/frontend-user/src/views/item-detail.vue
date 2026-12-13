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
            aria-label="播放音乐" :icon="VideoPlay"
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
            :icon="VideoPlay"
            type="success"
            @click="playMusic"
            style="margin-right: 8px;"
          >
            播放音乐
          </el-button>
          <el-button :type="item.is_liked ? 'success':'primary'" @click="toggleLike" :loading="op.like" :disabled="!authed">{{ item.is_liked ? '已点赞' : '点赞' }}</el-button>
          <el-button :type="item.is_collected ? 'warning':'info'" @click="toggleCollect" :loading="op.collect" :disabled="!authed">{{ item.is_collected ? '已收藏' : '收藏' }}</el-button>
          <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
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

    <section v-if="similar.length" class="section">
      <h3>接着听</h3>
      <div class="grid">
        <TrackCard v-for="m in similar" :key="m.id" :item="m" />
      </div>
    </section>

    <comment-list :item-id="id" />
    
    <!-- 移除本地audio标签 → 改用全局PlayerBar组件播放 -->
  </div>
</template>

<script setup>
import DOMPurify from 'dompurify'
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { VideoPlay } from '@element-plus/icons-vue'
import { assetUrl } from '../api/http'
import { 
  getItemDetail, 
  likeItem, 
  unlikeItem, 
  collectItem, 
  uncollectItem, 
  rateItem, 
  viewItem
} from '../api/items'
import { getItemBased } from '../api/recommend'
import TrackCard from '../components/TrackCard.vue'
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

const audioStore = useAudioStore()
const cover = computed(() => assetUrl(item.value?.cover_image))
const musicUrl = computed(() => assetUrl(item.value?.file_path))

function playMusic() {
  if (!musicUrl.value) {
    ElMessage.warning('暂无可用的音频文件')
    return
  }
  audioStore.updatePlayAudio(musicUrl.value, {
    title: item.value.name,
    artist: item.value.artist || item.value.category_name,
    album: item.value.album,
    cover: cover.value
  })
}

watch(id, async (itemId, _, onCleanup) => {
  if (!itemId) return
  const controller = new AbortController()
  const options = { signal: controller.signal }
  onCleanup(() => controller.abort())
  loading.value = true
  item.value = null
  op.value = { like: false, collect: false, rate: false }
  similar.value = []
  try {
    const { data } = await getItemDetail(itemId, options)
    if (controller.signal.aborted) return
    item.value = data
    myRating.value = data.user_rating || 0
    viewItem(itemId).catch(() => {})
  } catch (error) {
    if (!controller.signal.aborted && error.response?.status !== 404) {
      ElMessage.error('加载失败，请刷新重试')
    }
    return
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }

  try {
    const { data } = await getItemBased(itemId, options)
    if (!controller.signal.aborted) similar.value = data.recommendations || []
  } catch {
    // The main track remains playable if recommendations fail.
  }
}, { immediate: true })

async function toggleLike() {
  await toggleReaction('like', 'is_liked', 'like_count', likeItem, unlikeItem)
}

async function toggleCollect() {
  await toggleReaction('collect', 'is_collected', 'collect_count', collectItem, uncollectItem)
}

async function toggleReaction(key, flag, count, enable, disable) {
  const track = item.value
  const pending = op.value
  if (!track || !authed.value || pending[key]) return
  const next = !track[flag]
  pending[key] = true
  try {
    const { data } = await (next ? enable(track.id) : disable(track.id))
    if (item.value !== track) return
    track[flag] = next
    track[count] = data[count]
  } catch (error) {
    if (item.value === track) ElMessage.error(error.response?.data?.message || '操作失败，请重试')
  } finally {
    pending[key] = false
  }
}

async function onRate(v) {
  const track = item.value
  const pending = op.value
  if (!track || !authed.value) return
  if (pending.rate || v < 1 || v > 5) {
    myRating.value = track.user_rating || 0
    return
  }
  pending.rate = true
  try {
    const { data } = await rateItem(track.id, v)
    if (item.value !== track) return
    track.user_rating = v
    myRating.value = v
    track.avg_rating = data.avg_rating
  } catch (error) {
    if (item.value === track) {
      myRating.value = track.user_rating || 0
      ElMessage.error(error.response?.data?.message || '评分失败，请重试')
    }
  } finally {
    pending.rate = false
  }
}

</script>

<style scoped>
.detail { display: grid; grid-template-columns: minmax(0,1fr); gap: 16px; }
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
@media (max-width: 1024px) {
  .head { grid-template-columns: minmax(0,1fr); }
  .cover { width:min(100%,320px); aspect-ratio:1; margin:auto; }
  .grid { grid-template-columns: repeat(3,minmax(0,1fr)); }
}
@media (max-width: 640px) {
  .grid { grid-template-columns: repeat(2,minmax(0,1fr)); }
  .row :deep(.el-button) { margin:0 !important; }
}
</style>
