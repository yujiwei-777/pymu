<template>
  <el-carousel v-if="banners.length" height="320px" :interval="5000" arrow="always" indicator-position="outside">
    <el-carousel-item v-for="b in banners" :key="b.id">
      <div class="slide" @click="go(b.link_url)">
        <img :src="assetUrl(b.image_path)" :alt="b.title" />
        <div class="caption">
          <h3>{{ b.title }}</h3>
        </div>
      </div>
    </el-carousel-item>
  </el-carousel>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getBanners } from '../api/items'
import { assetUrl } from '../api/http'

const banners = ref([])
onMounted(async () => {
  try {
    const { data } = await getBanners()
    banners.value = data?.banners || []
  } catch (e) {
    // silent
  }
})

function go(url) {
  if (!url) return
  window.open(url, '_blank')
}
</script>

<style scoped>
.slide {
  position: relative;
  height: 320px;
  overflow: hidden;
  border-radius: var(--radius);
  box-shadow: 0 18px 44px rgba(0, 0, 0, 0.38), inset 0 0 0 1px rgba(255, 255, 255, 0.04);
}
img { width: 100%; height: 100%; object-fit: cover; display: block; filter: saturate(1.05); }
.caption {
  position: absolute;
  left: 20px;
  bottom: 20px;
  padding: 12px 16px;
  border-radius: 12px;
  background: linear-gradient(180deg, rgba(6, 10, 24, 0.72), rgba(6, 10, 24, 0.45));
  color:#fff;
  backdrop-filter: blur(6px);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.caption h3 { margin: 0; letter-spacing: 0.5px; }
</style>

