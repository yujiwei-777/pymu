<template>
  <div class="home">
    <banner-carousel />

    <section class="section">
      <div class="section-header">
        <div>
          <p class="eyebrow">Top Charts</p>
          <h2>热门音乐</h2>
        </div>
        <RouterLink to="/items">全部音乐</RouterLink>
      </div>
      <div class="grid">
        <movie-card v-for="m in popular" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
      </div>
    </section>

    <section class="section">
      <div class="section-header">
        <div>
          <p class="eyebrow">Fresh</p>
          <h2>新声速递</h2>
        </div>
        <RouterLink to="/items">去发现</RouterLink>
      </div>
      <div class="grid">
        <movie-card v-for="m in news" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
      </div>
    </section>

    <section class="section" v-if="user.isAuthed">
      <div class="section-header">
        <div>
          <p class="eyebrow">For You</p>
          <h2>个性化乐单</h2>
        </div>
        <RouterLink to="/recommend">查看全部</RouterLink>
      </div>
      <div class="grid">
        <movie-card v-for="m in personalized" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useUserStore } from '../store/user'
import { getPopular, getNew, getPersonalized } from '../api/recommend'
import BannerCarousel from '../components/banner-carousel.vue'
import MovieCard from '../components/movie-card.vue'

const user = useUserStore()
const popular = ref([])
const news = ref([])
const personalized = ref([])

onMounted(async () => {
  try {
    const [p, n] = await Promise.all([
      getPopular({ limit: 12 }),
      getNew({ limit: 12 })
    ])
    popular.value = p.data?.items || []
    news.value = n.data?.items || []
  } catch {}
  if (user.isAuthed) {
    try {
      const { data } = await getPersonalized({ page: 1, per_page: 12 })
      // personalized returns { recommendations: [...] }
      personalized.value = data?.recommendations || []
    } catch {}
  }
})
</script>

<style scoped>
.section { margin-top: 22px; padding: 12px 10px 4px; background: radial-gradient(600px 220px at 12% 0%, rgba(16, 192, 181, 0.08), transparent 65%); border-radius: 18px; }
.section-header { display:flex; align-items:flex-end; justify-content:space-between; margin: 6px 4px 14px; }
.section-header h2 { margin: 0; letter-spacing: 0.2px; }
.eyebrow { margin: 0 0 4px; font-size: 12px; letter-spacing: 1.5px; color: var(--theme-muted); text-transform: uppercase; }
.grid { display:grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px) { .grid { grid-template-columns: repeat(2, 1fr); } }
</style>

