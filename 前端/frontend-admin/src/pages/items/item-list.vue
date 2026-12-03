<template>
  <div class="item-list">
    <div class="page-header">
      <div>
        <h2 class="page-title">音乐管理</h2>
        <p class="page-desc">管理音乐信息、分类和状态</p>
      </div>
      <div class="page-actions">
        <el-input 
          v-model="query.search" 
          placeholder="搜索音乐名称/分类" 
          class="search-input"
          clearable 
          @clear="onSearch" 
          @keyup.enter="onSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button type="primary" :icon="Plus" @click="$router.push('/app/items/create')">
          新增音乐
        </el-button>
      </div>
    </div>

    <div class="card table-card">
      <div class="card-header">
        <div class="table-info">
          <span class="total-count">共 {{ pagination.total || 0 }} 首音乐</span>
        </div>
        <div class="table-actions">
          <el-button text :icon="Refresh" @click="fetchList" :loading="loading">
            刷新
          </el-button>
        </div>
      </div>

      <el-table 
        :data="list" 
        class="modern-table" 
        :loading="loading"
        stripe
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="55" />
        <el-table-column type="index" width="80" label="序号">
          <template #default="{ $index }">
            <span class="index-number">{{ (query.page - 1) * query.per_page + $index + 1 }}</span>
          </template>
        </el-table-column>
        
        <el-table-column label="音乐信息" min-width="280">
          <template #default="{ row }">
            <div class="item-info">
              <div class="item-cover">
                <el-image 
                  :src="img(row.cover_image || (row.images && row.images[0]))" 
                  class="cover-image"
                  fit="cover"
                  :preview-src-list="[img(row.cover_image || (row.images && row.images[0]))]"
                />
              </div>
              <div class="item-details">
                <div class="item-name">{{ row.name }}</div>
                <div class="item-category">
                  <el-tag size="small" type="info">{{ getCategoryName(row.category_id) || '未分类' }}</el-tag>
                </div>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <!-- Price column hidden but API still retrieves price data -->
        <!-- <el-table-column prop="price" label="价格" width="120">
          <template #default="{ row }">
            <div class="price-info">
              <span class="price">¥{{ row.price }}</span>
            </div>
          </template>
        </el-table-column> -->
        
        <el-table-column label="数据统计" min-width="200">
          <template #default="{ row }">
            <div class="stats-info">
              <div class="stat-item">
                <el-icon color="#409eff"><View /></el-icon>
                <span>{{ row.view_count || 0 }}</span>
              </div>
              <div class="stat-item">
                <el-icon color="#f56c6c"><StarFilled /></el-icon>
                <span>{{ row.like_count || 0 }}</span>
              </div>
              <div class="stat-item">
                <el-icon color="#e6a23c"><Star /></el-icon>
                <span>{{ row.collect_count || 0 }}</span>
              </div>
              <div class="stat-item">
                <el-icon color="#67c23a"><Trophy /></el-icon>
                <span>{{ row.avg_rating || '0.0' }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="row.status === 1 ? 'success' : 'info'" 
              size="small"
              class="status-tag"
            >
              {{ row.status === 1 ? '上架' : '下架' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            <div class="create-time">
              <el-icon size="14" color="#94a3b8"><Clock /></el-icon>
              <span>{{ formatDate(row.created_at) }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button 
                size="small" 
                text 
                type="primary"
                @click="$router.push(`/app/items/${row.id}`)"
              >
                详情
              </el-button>
              <el-button 
                size="small" 
                text 
                type="primary" 
                @click="$router.push(`/app/items/${row.id}/edit`)"
              >
                编辑
              </el-button>
                <el-popconfirm 
                title="确认删除该音乐？" 
                @confirm="onDelete(row)"
                width="200"
              >
                <template #reference>
                  <el-button size="small" text type="danger">删除</el-button>
                </template>
              </el-popconfirm>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-footer">
        <div class="batch-actions" v-if="selectedItems.length > 0">
          <span class="selected-info">已选择 {{ selectedItems.length }} 首音乐</span>
        </div>
        
        <el-pagination
          background
          layout="total, sizes, prev, pager, next, jumper"
          :page-sizes="[10, 20, 50, 100]"
          :page-size="query.per_page"
          :current-page="query.page"
          :total="pagination.total"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
          class="pagination"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { itemsApi } from '@/api/modules/items'
import { categoriesApi } from '@/api/modules/categories'
import { ElMessage } from 'element-plus'
import { resolveFileUrl } from '@/utils/file'
import { Search, Plus, Refresh, View, StarFilled, Star, Trophy, Clock } from '@element-plus/icons-vue'
import { api } from '@/api/http'

const list = ref([])
const categories = ref([])
const loading = ref(false)
const selectedItems = ref([])
const query = reactive({ page: 1, per_page: 10, search: '' })
const pagination = reactive({ total: 0 })

const img = (v) => resolveFileUrl(v)

function getCategoryName(categoryId) {
  if (!categoryId) return '未分类'
  const category = categories.value.find(cat => cat.id === categoryId)
  return category?.name || '未分类'
}

function formatDate(dateString) {
  if (!dateString) return '-'
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

async function fetchCategories() {
  try {
    const { data } = await categoriesApi.list({ per_page: 100 })
    if (Array.isArray(data)) {
      categories.value = data
    } else {
      categories.value = data?.items || []
    }
  } catch (error) {
    console.error('获取分类列表失败:', error)
  }
}

async function fetchList() {
  loading.value = true
  try {
    const { data } = await itemsApi.list(query)
    if (Array.isArray(data)) {
      list.value = data
      try {
        const statRes = await api.get('/admin/statistics')
        pagination.total = statRes?.data?.total_items || data.length || 0
      } catch (e) {
        pagination.total = data.length || 0
      }
    } else {
      list.value = data?.items || []
      pagination.total = data?.total || 0
    }
  } catch (error) {
    ElMessage.error('获取音乐列表失败')
    console.error('获取音乐列表失败:', error)
  } finally {
    loading.value = false
  }
}

function onSearch() { 
  query.page = 1
  fetchList() 
}

function handlePageChange(page) {
  query.page = page
  fetchList()
}

function handleSizeChange(size) {
  query.per_page = size
  query.page = 1
  fetchList()
}

function handleSelectionChange(selection) {
  selectedItems.value = selection
}

async function onDelete(row) {
  try {
    await itemsApi.remove(row.id)
    ElMessage.success('删除成功')
    fetchList()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除音乐失败:', error)
  }
}

// 如需批量状态更新，可在此处对接批量接口或逐条调用更新

onMounted(() => {
  fetchCategories()
  fetchList()
})
</script>

<style scoped>
.item-list {
  animation: fadeIn 0.6s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.page-title {
  margin: 0;
  font-size: 24px;
  font-weight: 700;
  color: var(--app-text);
}

.page-desc {
  margin: 4px 0 0 0;
  color: var(--app-text-light);
  font-size: 14px;
}

.search-input {
  width: 280px;
  margin-right: 12px;
}

.table-card {
  padding: 0;
  overflow: hidden;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--app-border);
  background: #fafbfc;
}

.table-info {
  display: flex;
  align-items: center;
  gap: 16px;
}

.total-count {
  font-size: 14px;
  color: var(--app-text-light);
  font-weight: 500;
}

.table-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.modern-table {
  background: transparent;
}

:deep(.el-table) {
  border: none;
}

:deep(.el-table th) {
  background: #f8fafc;
  color: var(--app-text);
  font-weight: 600;
  border-bottom: 1px solid var(--app-border);
}

:deep(.el-table td) {
  border-bottom: 1px solid #f1f5f9;
  padding: 12px 0;
}

:deep(.el-table tr:hover) {
  background: #f8fafc;
}

:deep(.el-table--striped .el-table__body tr.el-table__row--striped td) {
  background: #fafbfc;
}

.index-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  background: var(--app-primary-lighter);
  color: var(--app-primary);
  border-radius: 50%;
  font-size: 12px;
  font-weight: 600;
}

.item-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.item-cover {
  position: relative;
  overflow: hidden;
  border-radius: 8px;
  flex-shrink: 0;
}

.cover-image {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  border: 2px solid var(--app-border);
  transition: all 0.3s ease;
  cursor: pointer;
}

.cover-image:hover {
  transform: scale(1.05);
  border-color: var(--app-primary);
}

.item-details {
  flex: 1;
  min-width: 0;
}

.item-name {
  font-weight: 600;
  color: var(--app-text);
  font-size: 14px;
  margin-bottom: 6px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-category {
  display: flex;
  align-items: center;
}

/* Price styles removed since price column is hidden */
/* .price-info {
  display: flex;
  align-items: center;
}

.price {
  font-size: 16px;
  font-weight: 600;
  color: #f56c6c;
} */

.stats-info {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 12px;
  flex-wrap: nowrap;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--app-text-light);
}

.stat-item span {
  font-weight: 500;
  min-width: 16px;
}

.status-tag {
  font-weight: 500;
}

.create-time {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--app-text-light);
}

.action-buttons {
  display: flex;
  gap: 4px;
}

.table-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  background: #fafbfc;
  border-top: 1px solid var(--app-border);
}

.batch-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selected-info {
  font-size: 14px;
  color: var(--app-text-light);
  font-weight: 500;
}

.pagination {
  margin: 0;
}

:deep(.el-pagination) {
  --el-pagination-bg-color: transparent;
}

:deep(.el-pager li) {
  background: transparent;
  color: var(--app-text-light);
  transition: all 0.3s ease;
}

:deep(.el-pager li:hover) {
  color: var(--app-primary);
  background: var(--app-primary-lighter);
}

:deep(.el-pager li.is-active) {
  color: #fff;
  background: var(--app-primary);
}

:deep(.el-input__wrapper) {
  box-shadow: 0 0 0 1px var(--app-border) inset;
  transition: all 0.3s ease;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px var(--app-primary-light) inset;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px var(--app-primary) inset;
}
</style>
