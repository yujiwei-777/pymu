<template>
  <div class="items-page">
    <div class="card" style="padding:12px 12px 2px; margin-bottom:12px;">
      <el-form :inline="true" label-position="left" class="filters" @submit.prevent>
        <el-form-item label="风格/分类">
          <el-select v-model="filters.category_id" clearable placeholder="全部风格" style="min-width:180px" @change="applyFilters">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="filters.keyword" placeholder="歌曲 / 专辑 / 音乐人" clearable @keyup.enter.prevent="applyFilters" @clear="applyFilters" style="min-width:220px"/>
        </el-form-item>
        <el-form-item label="日期">
          <el-select v-model="filters.date_filter" clearable placeholder="不限" style="min-width:140px" @change="applyFilters">
            <el-option label="今日" value="today" />
            <el-option label="本周" value="week" />
            <el-option label="本月" value="month" />
            <el-option label="今年" value="year" />
          </el-select>
        </el-form-item>
        <!-- 价格筛选已隐藏 -->
        <el-form-item label="价格" style="display: none;">
          <el-input-number v-model="filters.price_min" :min="0" placeholder="最低" @change="applyFilters" />
          <span style="margin:0 8px;">-</span>
          <el-input-number v-model="filters.price_max" :min="0" placeholder="最高" @change="applyFilters" />
        </el-form-item>
        <el-form-item label="排序">
          <el-select v-model="sort.sort" style="min-width:160px" @change="applyFilters">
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
          <el-select v-model="sort.order" style="min-width:110px" @change="applyFilters">
            <el-option label="降序" value="desc" />
            <el-option label="升序" value="asc" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="applyFilters">筛选</el-button>
          <el-button @click="reset">重置</el-button>
        </el-form-item>
      </el-form>
    </div>

    <el-skeleton v-if="loading" :rows="5" animated />
    <el-alert v-else-if="error" :title="error" type="error" :closable="false">
      <el-button text @click="loadItems">重试</el-button>
    </el-alert>
    <el-empty v-else-if="list.length === 0" description="暂无音乐" />

    <div v-else class="grid">
      <movie-card v-for="m in list" :key="m.id" :item="m" @click="$router.push(`/items/${m.id}`)" />
    </div>

    <div style="display:flex; justify-content:center; margin: 14px 0;">
      <el-pagination background layout="prev, pager, next, jumper" :page-size="page.per_page" :total="page.total" :current-page="page.page" @current-change="changePage" />
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getItems, getCategories } from '../api/items'
import MovieCard from '../components/movie-card.vue'

const route = useRoute()
const router = useRouter()
const categories = ref([])
const list = ref([])
const loading = ref(false)
const error = ref('')
const defaultFilters = { category_id: undefined, keyword: '', date_filter: undefined, price_min: undefined, price_max: undefined }
const defaultSort = { sort: 'created', order: 'desc' }
const filters = reactive({ ...defaultFilters })
const sort = reactive({ ...defaultSort })
const page = reactive({ page: 1, per_page: 20, total: 0 })
let activeRequest

function queryValue(value) {
  return typeof value === 'string' && value.trim() ? value.trim() : undefined
}

function queryNumber(value) {
  const raw = queryValue(value)
  return raw !== undefined && Number.isFinite(Number(raw)) ? Number(raw) : undefined
}

async function loadItems() {
  activeRequest?.abort()
  const controller = new AbortController()
  activeRequest = controller
  loading.value = true
  error.value = ''
  const params = { ...filters, ...sort, page: page.page, per_page: page.per_page }
  try {
    const { data } = await getItems(params, { signal: controller.signal })
    if (controller.signal.aborted) return
    list.value = data.items
    page.total = data.total
  } catch {
    if (!controller.signal.aborted) error.value = '音乐列表加载失败，请重试'
  } finally {
    if (activeRequest === controller) loading.value = false
  }
}

function navigate(pageNumber) {
  const values = { ...filters, ...sort, keyword: filters.keyword.trim(), page: pageNumber, per_page: page.per_page }
  const query = Object.fromEntries(
    Object.entries(values)
      .filter(([, value]) => value !== undefined && value !== null && value !== '')
      .map(([key, value]) => [key, String(value)])
  )
  if (Object.keys(query).length === Object.keys(route.query).length &&
      Object.entries(query).every(([key, value]) => route.query[key] === value)) {
    loadItems()
    return
  }
  router.replace({ path: '/items', query })
}

function applyFilters() {
  navigate(1)
}

function changePage(number) {
  if (!loading.value && number !== page.page) navigate(number)
}

function reset() {
  Object.assign(filters, defaultFilters)
  Object.assign(sort, defaultSort)
  applyFilters()
}

watch(() => route.path === '/items' ? route.query : undefined, (query) => {
  if (!query) return
  Object.assign(filters, {
    category_id: queryNumber(query.category_id),
    keyword: queryValue(query.keyword) || '',
    date_filter: queryValue(query.date_filter),
    price_min: queryNumber(query.price_min),
    price_max: queryNumber(query.price_max)
  })
  sort.sort = queryValue(query.sort) || defaultSort.sort
  sort.order = query.order === 'asc' ? 'asc' : 'desc'
  page.page = Math.max(1, Math.trunc(queryNumber(query.page) ?? 1))
  page.per_page = Math.min(100, Math.max(1, Math.trunc(queryNumber(query.per_page) ?? 20)))
  loadItems()
}, { immediate: true })

onMounted(async () => {
  try {
    const { data } = await getCategories()
    categories.value = data.categories
  } catch {
    categories.value = []
  }
})

onUnmounted(() => activeRequest?.abort())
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
