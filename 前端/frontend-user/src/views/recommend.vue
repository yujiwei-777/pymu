<template>
  <div class="recommend-page">
    <el-tabs v-model="active">
      <el-tab-pane label="个性化乐单" name="personal">
        <template #label>
          <span>个性化乐单</span>
        </template>
        <el-empty v-if="!user.isAuthed" description="请先登录以获取你的专属乐单" />
        <div v-else>
          <el-skeleton v-if="personal.loading" :rows="4" animated />
          <el-alert v-else-if="personal.error" title="个性化乐单加载失败" type="error" :closable="false">
            <el-button text @click="loadPersonal">重试</el-button>
          </el-alert>
          <el-empty v-else-if="!personal.list.length" description="暂无推荐曲目" />
          <div v-else class="grid">
            <movie-card v-for="m in personal.list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
          </div>
          <div v-if="personal.total > personal.per_page" style="display:flex;justify-content:center;margin:14px 0;">
            <el-pagination background layout="prev, pager, next" :total="personal.total" :page-size="personal.per_page" :current-page="personal.page" @current-change="(p)=>{personal.page=p; loadPersonal()}" />
          </div>
        </div>
      </el-tab-pane>
      <el-tab-pane label="热门音乐" name="popular">
        <div style="display:flex;gap:12px;align-items:center;margin-bottom:12px;">
          <el-select v-model="popular.category_id" clearable placeholder="全部风格" style="min-width:180px" @change="loadPopular">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </div>
        <el-skeleton v-if="popular.loading" :rows="4" animated />
        <el-alert v-else-if="popular.error" title="热门音乐加载失败" type="error" :closable="false">
          <el-button text @click="loadPopular">重试</el-button>
        </el-alert>
        <el-empty v-else-if="!popular.list.length" description="当前分类暂无热门曲目" />
        <div v-else class="grid">
          <movie-card v-for="m in popular.list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, reactive, ref } from 'vue'
import { useUserStore } from '../store/user'
import { getPersonalized, getPopular } from '../api/recommend'
import { getCategories } from '../api/items'
import MovieCard from '../components/movie-card.vue'

const user = useUserStore()
const active = ref('personal')
const personal = reactive({ list: [], page: 1, per_page: 20, total: 0, loading: false, error: false })
const popular = reactive({ list: [], category_id: undefined, loading: false, error: false })
const categories = ref([])
const requests = new Map()

function loadPersonal() {
  if (!user.isAuthed) return
  return loadRecommendations(personal, getPersonalized, { page: personal.page, per_page: personal.per_page }, 'recommendations')
}
function loadPopular() {
  return loadRecommendations(popular, getPopular, { category_id: popular.category_id, limit: 20 }, 'items')
}

async function loadRecommendations(state, request, params, key) {
  requests.get(state)?.abort()
  const controller = new AbortController()
  requests.set(state, controller)
  state.loading = true
  state.error = false
  try {
    const { data } = await request(params, { signal: controller.signal })
    if (controller.signal.aborted) return
    state.list = data[key]
    if (state === personal) state.total = data.total
  } catch {
    if (!controller.signal.aborted) state.error = true
  } finally {
    if (!controller.signal.aborted) {
      state.loading = false
      requests.delete(state)
    }
  }
}
async function loadCategories() { try { const { data } = await getCategories(); categories.value = data?.categories || [] } catch {} }

onMounted(() => { loadCategories(); loadPersonal(); loadPopular() })
onUnmounted(() => requests.forEach(controller => controller.abort()))
</script>

<style scoped>
.grid { display:grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px) { .grid { grid-template-columns: repeat(2, 1fr); } }
</style>

