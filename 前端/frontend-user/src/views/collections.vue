<template>
  <div class="collections-page">
    <h2>我的音乐收藏</h2>
    <el-empty v-if="list.length===0" description="暂无收藏的音乐" />
    <div v-else class="grid">
      <div class="card item" v-for="m in list" :key="m.id">
        <movie-card :item="m" @click="$router.push(`/items/${m.id}`)" />
        <div style="padding:10px; display:flex; justify-content:flex-end;">
          <el-popconfirm title="取消收藏该音乐？" @confirm="remove(m.id)">
            <template #reference>
              <el-button type="danger" link>取消收藏</el-button>
            </template>
          </el-popconfirm>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getCollections } from '../api/user'
import { uncollectItem } from '../api/items'
import MovieCard from '../components/movie-card.vue'

const list = ref([])
async function load() {
  try { const { data } = await getCollections(); list.value = data?.items || data || [] } catch {}
}
async function remove(id) { try { await uncollectItem(id); list.value = list.value.filter(i=>i.id!==id) } catch{} }
onMounted(load)
</script>

<style scoped>
.grid { display:grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(2, 1fr); } }
</style>
