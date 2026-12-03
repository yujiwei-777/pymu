<template>
  <div class="card album" @click="$emit('click')">
    <div class="thumb">
      <img :src="cover" :alt="item.name" loading="lazy" />
      <div class="badge" v-if="item.avg_rating">评分 {{ Number(item.avg_rating).toFixed(1) }}</div>
      <div class="vinyl"></div>
    </div>
    <div class="info">
      <div class="title" :title="item.name">{{ item.name }}</div>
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

const props = defineProps({ item: { type: Object, required: true } })

const cover = computed(() => {
  const i = props.item
  const path = i.cover_image || (Array.isArray(i.images) && i.images[0]) || ''
  return assetUrl(path)
})
</script>

<style scoped>
.album {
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
.vinyl {
  position: absolute;
  right: -18%;
  bottom: -18%;
  width: 70%;
  aspect-ratio: 1 / 1;
  border-radius: 50%;
  background: radial-gradient(circle at 40% 40%, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0) 45%),
    conic-gradient(from 0deg, rgba(16, 192, 181, 0.35), rgba(243, 178, 76, 0.35), rgba(16, 192, 181, 0.28));
  opacity: .85;
  filter: blur(0.4px);
}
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
  font-weight: 800;
  line-height: 1.35;
  max-height: 2.7em;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  font-family: "Sora", "Space Grotesk", "Segoe UI", system-ui, sans-serif;
}
.meta { margin-top: 10px; display: flex; gap: 10px; align-items: center; color: var(--theme-muted); font-size: 12px; }
.tag { background: rgba(16, 192, 181, 0.14); color: #8ff4ec; border-radius: 10px; padding: 3px 8px; font-weight: 700; border: 1px solid rgba(16, 192, 181, 0.26); }
.stat { color: var(--theme-muted); }
</style>
