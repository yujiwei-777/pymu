<template>
  <div class="config-list">
    <div class="page-header">
      <div>
        <h2 class="page-title">系统配置</h2>
        <p class="page-desc">管理系统各项配置参数和设置</p>
      </div>
      <div class="page-actions">
        <el-input 
          v-model="query.search" 
          placeholder="搜索配置键名/说明" 
          class="search-input"
          clearable 
          @clear="onSearch" 
          @keyup.enter="onSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="query.type" placeholder="类型筛选" class="type-filter" @change="onSearch">
          <el-option label="全部" :value="undefined" />
          <el-option label="字符串" value="string" />
          <el-option label="数字" value="number" />
          <el-option label="布尔值" value="boolean" />
          <el-option label="JSON" value="json" />
        </el-select>
        <el-button type="primary" :icon="Plus" @click="$router.push('/app/configs/create')">
          新增配置
        </el-button>
      </div>
    </div>

    <div class="card table-card">
      <div class="card-header">
        <div class="table-info">
          <span class="total-count">共 {{ pagination.total || 0 }} 项配置</span>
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
        
        <el-table-column label="配置信息" min-width="300">
          <template #default="{ row }">
            <div class="config-info">
              <div class="config-header">
                <div class="config-key">{{ row.config_key }}</div>
                <el-tag 
                  size="small" 
                  :type="getTypeTagType(row.config_type)"
                  class="config-type"
                >
                  {{ getTypeLabel(row.config_type) }}
                </el-tag>
              </div>
              <div class="config-desc" v-if="row.description">
                {{ row.description }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="配置值" min-width="280">
          <template #default="{ row }">
            <div class="config-value">
              <div class="value-display" :class="{ 'is-json': row.config_type === 'json' }">
                {{ formatValue(row.config_value, row.config_type) }}
              </div>
              <el-button 
                size="small" 
                text 
                type="primary" 
                @click="copyValue(row.config_value)"
                class="copy-btn"
              >
                <el-icon><CopyDocument /></el-icon>
              </el-button>
            </div>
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
                @click="$router.push(`/app/configs/${row.id}/edit`)"
              >
                编辑
              </el-button>
              <el-popconfirm 
                title="确认删除该配置？" 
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
        <div class="batch-actions" v-if="selectedConfigs.length > 0">
          <span class="selected-info">已选择 {{ selectedConfigs.length }} 项配置</span>
          <el-button size="small" @click="exportConfigs">导出配置</el-button>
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
import { configsApi } from '@/api/modules/configs'
import { ElMessage } from 'element-plus'
import { Search, Plus, Refresh, CopyDocument, Clock } from '@element-plus/icons-vue'

const list = ref([])
const loading = ref(false)
const selectedConfigs = ref([])
const query = reactive({ page: 1, per_page: 10, search: '', type: undefined })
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

function getTypeTagType(type) {
  const typeMap = {
    'string': 'primary',
    'number': 'success',
    'boolean': 'warning',
    'json': 'info'
  }
  return typeMap[type] || 'primary'
}

function getTypeLabel(type) {
  const labelMap = {
    'string': '字符串',
    'number': '数字',
    'boolean': '布尔值',
    'json': 'JSON'
  }
  return labelMap[type] || type
}

function formatValue(value, type) {
  if (!value && value !== 0 && value !== false) return '-'
  
  if (type === 'json') {
    try {
      return JSON.stringify(JSON.parse(value), null, 2)
    } catch (e) {
      return value
    }
  }
  
  if (type === 'boolean') {
    return value === true || value === 'true' ? '是' : '否'
  }
  
  if (typeof value === 'string' && value.length > 100) {
    return value.substring(0, 100) + '...'
  }
  
  return value
}

async function fetchList() {
  loading.value = true
  try {
    const { data } = await configsApi.list(query)
    if (Array.isArray(data)) {
      list.value = data
      pagination.total = data.length || 0
    } else {
      list.value = data?.items || []
      pagination.total = data?.total || 0
    }
  } catch (error) {
    ElMessage.error('获取配置列表失败')
    console.error('获取配置列表失败:', error)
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
  selectedConfigs.value = selection
}

async function onDelete(row) {
  try {
    await configsApi.remove(row.id)
    ElMessage.success('删除成功')
    fetchList()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除配置失败:', error)
  }
}

async function copyValue(value) {
  try {
    await navigator.clipboard.writeText(String(value))
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

function exportConfigs() {
  ElMessage.info('当前不支持导出配置')
}

onMounted(fetchList)
</script>

<style scoped>
.config-list {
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

.type-filter {
  width: 120px;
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

.config-info {
  padding: 8px 0;
}

.config-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.config-key {
  font-family: 'Consolas', 'Monaco', monospace;
  font-weight: 600;
  color: var(--app-text);
  font-size: 14px;
  background: #f0f2f5;
  padding: 4px 8px;
  border-radius: 4px;
}

.config-type {
  font-weight: 500;
}

.config-desc {
  font-size: 13px;
  color: var(--app-text-light);
  line-height: 1.4;
}

.config-value {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}

.value-display {
  flex: 1;
  background: #f8fafc;
  padding: 12px;
  border-radius: 6px;
  border-left: 3px solid var(--app-primary);
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
  color: var(--app-text);
  line-height: 1.4;
  word-break: break-all;
  max-height: 80px;
  overflow-y: auto;
}

.value-display.is-json {
  white-space: pre-wrap;
}

.copy-btn {
  flex-shrink: 0;
  margin-top: 8px;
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
