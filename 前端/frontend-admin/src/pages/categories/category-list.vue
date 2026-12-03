<template>
  <div class="category-list">
    <div class="page-header">
      <div>
        <h2 class="page-title">分类管理</h2>
        <p class="page-desc">管理音乐分类信息和状态</p>
      </div>
      <div class="page-actions">
        <el-input 
          v-model="query.search" 
          placeholder="搜索分类名称/描述" 
          class="search-input"
          clearable 
          @clear="onSearch" 
          @keyup.enter="onSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button type="primary" :icon="Plus" @click="$router.push('/app/categories/create')">
          新增分类
        </el-button>
      </div>
    </div>

    <div class="card table-card">
      <div class="card-header">
        <div class="table-info">
          <span class="total-count">共 {{ pagination.total || 0 }} 个分类</span>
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
        
        <el-table-column label="分类信息" min-width="200">
          <template #default="{ row }">
            <div class="category-info">
              <div class="category-icon">
                <el-icon size="24" color="#409eff"><FolderOpened /></el-icon>
              </div>
              <div class="category-details">
                <div class="category-name">{{ row.name }}</div>
                <div class="category-desc">{{ row.description || '暂无描述' }}</div>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="sort_order" label="排序" width="100">
          <template #default="{ row }">
            <span class="sort-order">{{ row.sort_order || 0 }}</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="row.status === 1 ? 'success' : 'info'" 
              size="small"
              class="status-tag"
            >
              {{ row.status === 1 ? '启用' : '禁用' }}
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
        
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button 
                size="small" 
                text 
                type="primary" 
                @click="$router.push(`/app/categories/${row.id}/edit`)"
              >
                编辑
              </el-button>
              <el-popconfirm 
                title="确认删除该分类？" 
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
        <div class="batch-actions" v-if="selectedCategories.length > 0">
          <span class="selected-info">已选择 {{ selectedCategories.length }} 个分类</span>
          <el-button size="small" @click="batchEnable">批量启用</el-button>
          <el-button size="small" @click="batchDisable">批量禁用</el-button>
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
import { categoriesApi } from '@/api/modules/categories'
import { ElMessage } from 'element-plus'
import { Search, Plus, Refresh, FolderOpened, Clock } from '@element-plus/icons-vue'
import { api } from '@/api/http'

const list = ref([])
const loading = ref(false)
const selectedCategories = ref([])
const query = reactive({ page: 1, per_page: 10, search: '' })
const pagination = reactive({ total: 0 })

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

async function fetchList() {
  loading.value = true
  try {
    const { data } = await categoriesApi.list(query)
    if (Array.isArray(data)) {
      list.value = data
      try {
        const statRes = await api.get('/admin/statistics')
        pagination.total = statRes?.data?.total_categories || data.length || 0
      } catch (e) {
        pagination.total = data.length || 0
      }
    } else {
      list.value = data?.items || []
      pagination.total = data?.total || 0
    }
  } catch (error) {
    ElMessage.error('获取分类列表失败')
    console.error('获取分类列表失败:', error)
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
  selectedCategories.value = selection
}

async function onDelete(row) {
  try {
    await categoriesApi.remove(row.id)
    ElMessage.success('删除成功')
    fetchList()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除分类失败:', error)
  }
}

function batchEnable() {
  ElMessage.info('当前不支持批量启用')
}

function batchDisable() {
  ElMessage.info('当前不支持批量禁用')
}

onMounted(fetchList)
</script>

<style scoped>
.category-list {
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
  padding: 16px 0;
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

.category-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.category-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: #e3f2fd;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.category-icon:hover {
  transform: scale(1.05);
  background: #bbdefb;
}

.category-details {
  flex: 1;
}

.category-name {
  font-weight: 600;
  color: var(--app-text);
  font-size: 14px;
  margin-bottom: 2px;
}

.category-desc {
  font-size: 13px;
  color: var(--app-text-light);
}

.sort-order {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 24px;
  background: #f0f2f5;
  color: var(--app-text);
  border-radius: 4px;
  font-weight: 500;
  font-size: 12px;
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
