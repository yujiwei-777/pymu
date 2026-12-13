<template>
  <div class="home">
    <banner-carousel />

    <section class="section" v-if="popular.length || failed.popular">
      <div class="section-header">
        <div>
          <p class="eyebrow">Top Charts</p>
          <h2>热门音乐</h2>
        </div>
        <RouterLink to="/items">全部音乐</RouterLink>
      </div>
      <el-alert v-if="failed.popular" title="热门音乐加载失败" type="error" :closable="false"><el-button text @click="load('popular')">重试</el-button></el-alert>
      <div class="grid">
        <TrackCard v-for="m in popular" :key="m.id" :item="m" />
      </div>
    </section>

    <section class="section" v-if="showNews || failed.news">
      <div class="section-header">
        <div>
          <p class="eyebrow">Fresh</p>
          <h2>新声速递</h2>
        </div>
        <RouterLink to="/items">去发现</RouterLink>
      </div>
      <el-alert v-if="failed.news" title="新声速递加载失败" type="error" :closable="false"><el-button text @click="load('news')">重试</el-button></el-alert>
      <div class="grid">
        <TrackCard v-for="m in news" :key="m.id" :item="m" />
      </div>
    </section>

    <el-empty v-if="empty" description="曲库暂无音乐" />
    <section class="section" v-if="user.isAuthed && (personalized.length || failed.personalized)">
      <div class="section-header">
        <div>
          <p class="eyebrow">For You</p>
          <h2>个性化乐单</h2>
        </div>
        <RouterLink to="/recommend">查看全部</RouterLink>
      </div>
      <el-alert v-if="failed.personalized" title="个性化乐单加载失败" type="error" :closable="false"><el-button text @click="load('personalized')">重试</el-button></el-alert>
      <div class="grid">
        <TrackCard v-for="m in personalized" :key="m.id" :item="m" />
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useUserStore } from '../store/user'
import { getPopular, getNew, getPersonalized } from '../api/recommend'
import BannerCarousel from '../components/banner-carousel.vue'
import TrackCard from '../components/TrackCard.vue'

const user = useUserStore()
const popular = ref([])
const news = ref([])
const personalized = ref([])

const failed = reactive({})
const ready = ref(false)
const showNews = computed(() => news.value.some(track => !popular.value.some(hit => hit.id === track.id)))
const empty = computed(() => ready.value && !popular.value.length && !news.value.length && !failed.popular && !failed.news)
const sections = {
  popular: [popular, () => getPopular({limit:12})],
  news: [news, () => getNew({limit:12})],
  personalized: [personalized, () => getPersonalized({page:1, per_page:12})]
}

async function load(key) {
  failed[key] = false
  const [target, fetchList] = sections[key]
  try {
    const { data } = await fetchList()
    target.value = data.items ?? data.recommendations ?? []
  } catch {
    failed[key] = true
  }
}

onMounted(async () => {
  if (user.isAuthed) load('personalized')
  await Promise.all([load('popular'), load('news')])
  ready.value = true
})
</script>

<style scoped>
.section { margin-top: 22px; padding: 12px 10px 4px; background: radial-gradient(600px 220px at 12% 0%, rgba(16, 192, 181, 0.08), transparent 65%); border-radius: 18px; }
.section-header { display:flex; align-items:flex-end; justify-content:space-between; margin: 6px 4px 14px; }
.section-header h2 { margin: 0; letter-spacing: 0.2px; }
.eyebrow { margin: 0 0 4px; font-size: 12px; letter-spacing: 1.5px; color: var(--theme-muted); text-transform: uppercase; }
.grid { display:grid; grid-template-columns: repeat(auto-fit,minmax(205px,1fr)); gap: 14px; }
.grid > :only-child {max-width:320px}
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px) { .grid { grid-template-columns: repeat(2, 1fr); } }
</style>

