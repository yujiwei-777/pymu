<template>
  <div class="card album">
    <div class="thumb">
      <img :src="cover" :alt="item.name" loading="lazy" />
      <div class="badge" v-if="item.avg_rating">评分 {{ Number(item.avg_rating).toFixed(1) }}</div>
      <button v-if="item.file_path" class="listen" :aria-label="`试听${item.name}`" :title="`试听${item.name}`" @click="play">
        <el-icon :size="24"><VideoPlay /></el-icon>
      </button>
    </div>
    <div class="info">
      <RouterLink class="title" :to="`/items/${item.id}`" :title="item.name">{{ item.name }}</RouterLink>
      <div class="reason" v-if="reason">{{ reason }}</div>
      <div class="meta">
        <span v-if="item.category_name" class="tag">{{ item.category_name }}</span>
        <span class="stat">赞 {{ item.like_count || 0 }}</span>
        <span class="stat">评论 {{ item.comment_count || 0 }}</span>
      </div>
    </div>
  </div>
  
</template>

<script setup>
import { computed } from 'vue'
import { assetUrl } from '../api/http'
import { VideoPlay } from '@element-plus/icons-vue'
import { useAudioStore } from '../store/audio'

const props = defineProps({ item: { type: Object, required: true } })
const audio = useAudioStore()
function play() {
  const track = props.item
  audio.updatePlayAudio(assetUrl(track.file_path), {
    title: track.name, cover: cover.value, artist: track.artist || track.category_name, album: track.album
  })
}
const reasons = { collaborative: '听众偏好相近', genre: '同风格曲目', popular: '热门精选' }
const reason = computed(() => reasons[props.item.recommendation_reason])

const cover = computed(() => {
  const i = props.item
  const path = i.cover_image || (Array.isArray(i.images) && i.images[0]) || ''
  return assetUrl(path)
})
</script>

<style scoped>
.album {
  position: relative;
  min-width: 0;
  cursor: pointer;
  overflow: hidden;
  border-radius: var(--radius);
  transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease;
  border: 1px solid rgba(255, 255, 255, 0.04);
  background: linear-gradient(160deg, rgba(17, 27, 46, 0.9), rgba(10, 18, 34, 0.94));
}
.album:hover {
  transform: translateY(-6px);
  box-shadow: 0 22px 42px rgba(0, 0, 0, 0.35), inset 0 0 0 1px rgba(16, 192, 181, 0.18);
  border-color: rgba(16, 192, 181, 0.3);
}
.thumb {
  position: relative;
  aspect-ratio: 1 / 1;
  background: radial-gradient(circle at 22% 20%, rgba(16, 192, 181, 0.14), transparent 40%), #0f1728;
  overflow: hidden;
}
.thumb img { width: 100%; height: 100%; object-fit: cover; display: block; filter: saturate(1.05); }
.listen { position:absolute; bottom:10px; right:10px; z-index:2; width:42px; height:42px; display:grid; place-items:center; border:0; border-radius:50%; color:#072723; background:#66f3dc; cursor:pointer; }
.listen:hover { background:white; }
.title::after { content:''; position:absolute; inset:0; z-index:1; }
.badge {
  position: absolute;
  right: 12px;
  top: 12px;
  background: linear-gradient(135deg, #0ff2e6, #10c0b5);
  color: #04121a;
  padding: 2px 10px;
  border-radius: 999px;
  font-weight: 800;
  font-size: 12px;
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.25);
}
.info { padding: 12px 14px 14px; }
.title {
  color: inherit;
  text-decoration: none;
  font-weight: 800;
  line-height: 1.35;
  max-height: 2.7em;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  font-family: "Sora", "Space Grotesk", "Segoe UI", system-ui, sans-serif;
}
.reason { margin-top: 5px; font-size: 13px; color: #8ff4ec; }
.meta { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; color: var(--theme-muted); font-size: 12px; }
.tag { background: rgba(16, 192, 181, 0.14); color: #8ff4ec; border-radius: 10px; padding: 3px 8px; font-weight: 700; border: 1px solid rgba(16, 192, 181, 0.26); }
.stat { color: var(--theme-muted); }
</style>
