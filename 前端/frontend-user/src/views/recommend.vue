<template>
  <div class="recommend-page">
    <el-tabs v-model="active">
      <el-tab-pane label="个性化乐单" name="personal">
        <template #label>
          <span>个性化乐单</span>
        </template>
        <el-empty v-if="!user.isAuthed" description="请先登录以获取你的专属乐单" />
        <div v-else>
          <div class="grid">
            <movie-card v-for="m in personal.list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
          </div>
          <div style="display:flex;justify-content:center;margin:14px 0;">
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
        <div class="grid">
          <movie-card v-for="m in popular.list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useUserStore } from '../store/user'
import { getPersonalized, getPopular } from '../api/recommend'
import { getCategories } from '../api/items'
import MovieCard from '../components/movie-card.vue'

const user = useUserStore()
const active = ref('personal')
const personal = reactive({ list: [], page: 1, per_page: 20, total: 0 })
const popular = reactive({ list: [], category_id: undefined })
const categories = ref([])

async function loadPersonal() {
  if (!user.isAuthed) return
  const { data } = await getPersonalized({ page: personal.page, per_page: personal.per_page })
  personal.list = data?.recommendations || []
  personal.total = data?.total || 0
}
async function loadPopular() {
  const { data } = await getPopular({ category_id: popular.category_id, limit: 20 })
  popular.list = data?.items || []
}
async function loadCategories() { try { const { data } = await getCategories(); categories.value = data?.categories || [] } catch {} }

onMounted(() => { loadCategories(); loadPersonal(); loadPopular() })
</script>

<style scoped>
.grid { display:grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px) { .grid { grid-template-columns: repeat(2, 1fr); } }
</style>

