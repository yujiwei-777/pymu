<template>
  <div class="items-page">
    <div class="card" style="padding:12px 12px 2px; margin-bottom:12px;">
      <el-form :inline="true" label-position="left" class="filters">
        <el-form-item label="风格/分类">
          <el-select v-model="filters.category_id" clearable placeholder="全部风格" style="min-width:180px" @change="reload">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="歌曲 / 专辑 / 音乐人" clearable @keyup.enter="reload" style="min-width:220px"/>
        </el-form-item>
        <el-form-item label="日期">
          <el-select v-model="filters.date_filter" clearable placeholder="不限" style="min-width:140px" @change="reload">
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
            <el-option label="本月" value="month" />
            <el-option label="今年" value="year" />
          </el-select>
        </el-form-item>
        <!-- 价格筛选已隐藏 -->
        <el-form-item label="价格" style="display: none;">
          <el-input-number v-model="filters.price_min" :min="0" placeholder="最低" @change="reload" />
          <span style="margin:0 8px;">-</span>
          <el-input-number v-model="filters.price_max" :min="0" placeholder="最高" @change="reload" />
        </el-form-item>
        <el-form-item label="排序">
          <el-select v-model="sort.sort" style="min-width:160px" @change="reload">
            <el-option label="创建时间" value="created" />
            <el-option label="热度分数" value="hot" />
            <el-option label="平均评分" value="rating" />
            <!-- 价格排序已隐藏 -->
            <el-option label="价格" value="price" style="display: none;" />
            <el-option label="浏览量" value="view_count" />
            <el-option label="点赞数" value="like_count" />
            <el-option label="评论数" value="comment_count" />
            <el-option label="收藏数" value="collect_count" />
          </el-select>
          <el-select v-model="sort.order" style="min-width:110px" @change="reload">
            <el-option label="降序" value="desc" />
            <el-option label="升序" value="asc" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="reload">筛选</el-button>
          <el-button @click="reset">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <el-skeleton v-if="loading" :rows="5" animated />
    <el-empty v-else-if="list.length === 0" description="暂无音乐" />

    <div v-else class="grid">
      <movie-card v-for="m in list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
    </div>

    <div style="display:flex; justify-content:center; margin: 14px 0;">
      <el-pagination background layout="prev, pager, next, jumper" :page-size="page.per_page" :total="page.total" :current-page="page.page" @current-change="(p)=>{page.page=p; reload()}" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getItems, getCategories } from '../api/items'
import MovieCard from '../components/movie-card.vue'

const route = useRoute()
const router = useRouter()
const categories = ref([])
const list = ref([])
const loading = ref(false)
const filters = reactive({ category_id: undefined, keyword: route.query.keyword || '', date_filter: undefined, price_min: undefined, price_max: undefined })
const sort = reactive({ sort: 'created', order: 'desc' })
const page = reactive({ page: 1, per_page: 20, total: 0 })

async function loadCategories() {
  try { const { data } = await getCategories(); categories.value = data?.categories || [] } catch {}
}

async function reload() {
  loading.value = true
  try {
    const params = { ...filters, ...sort, page: page.page, per_page: page.per_page }
    if (!params.keyword) delete params.keyword
    const { data } = await getItems(params)
    list.value = data?.items || []
    page.total = data?.total || 0
    router.replace({ path: '/items', query: { ...filters, ...sort, page: page.page, per_page: page.per_page } })
  } finally { loading.value = false }
}

function reset() {
  Object.assign(filters, { category_id: undefined, keyword: '', date_filter: undefined, price_min: undefined, price_max: undefined })
  Object.assign(sort, { field: 'created', order: 'desc' })
  Object.assign(page, { page: 1, per_page: 20 })
  reload()
}

onMounted(() => { loadCategories(); reload() })
watch(() => route.query.keyword, (k) => { if (typeof k === 'string') { filters.keyword = k; reload() } })
</script>

<style scoped>
.items-page { display: grid; gap: 12px; }
.grid { display:grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }
@media (max-width: 1200px) { .grid { grid-template-columns: repeat(4, 1fr); } }
@media (max-width: 920px) { .grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 640px) { .grid { grid-template-columns: repeat(2, 1fr); } }
.filters :deep(.el-form-item) { margin-right: 12px; }
.filters { background: radial-gradient(340px 160px at 20% 20%, rgba(16, 192, 181, 0.08), transparent 60%); border-radius: 14px; }
</style>
