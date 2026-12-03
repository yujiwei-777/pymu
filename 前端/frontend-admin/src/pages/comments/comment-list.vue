<template>
  <div class="comment-list">
    <div class="page-header">
      <div>
        <h2 class="page-title">评论管理</h2>
        <p class="page-desc">管理用户评论内容和审核状态</p>
      </div>
      <div class="page-actions">
        <el-input 
          v-model="query.search" 
          placeholder="搜索评论内容/用户" 
          class="search-input"
          clearable 
          @clear="onSearch" 
          @keyup.enter="onSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select v-model="query.status" placeholder="状态筛选" class="status-filter" @change="onSearch">
          <el-option label="全部" :value="undefined" />
          <el-option label="已通过" :value="1" />
          <el-option label="已隐藏" :value="0" />
        </el-select>
      </div>
    </div>

    <div class="card table-card">
      <div class="card-header">
        <div class="table-info">
          <span class="total-count">共 {{ pagination.total || 0 }} 条评论</span>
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
        
        <el-table-column label="评论信息" min-width="300">
          <template #default="{ row }">
            <div class="comment-info">
              <div class="comment-header">
                <div class="user-info">
                  <el-avatar :size="32" class="user-avatar">
                    <el-icon><User /></el-icon>
                  </el-avatar>
                  <span class="username">{{ getUserName(row.user_id) }}</span>
                </div>
                <div class="comment-rating">
                  <el-rate 
                    v-model="row.rating" 
                    disabled 
                    size="small" 
                    show-score 
                    text-color="#ff9900"
                  />
                </div>
              </div>
              <div class="comment-content">
                {{ row.content || '暂无评论内容' }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="关联音乐" min-width="160">
          <template #default="{ row }">
            <div class="item-link" v-if="row.item_id">
              <el-link type="primary" @click="$router.push(`/app/items/${row.item_id}`)">
                {{ getItemName(row.item_id) }}
              </el-link>
            </div>
            <span v-else class="no-item">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="row.status === 1 ? 'success' : 'warning'" 
              size="small"
              class="status-tag"
            >
              {{ row.status === 1 ? '通过' : '隐藏' }}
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
        
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <div class="action-buttons">
              <el-button 
                size="small" 
                text 
                type="primary"
                @click="$router.push(`/app/comments/${row.id}`)"
              >
                详情
              </el-button>
              <el-button 
                size="small" 
                text 
                type="success" 
                @click="setStatus(row, 1)"
                v-if="row.status !== 1"
              >
                通过
              </el-button>
              <el-button 
                size="small" 
                text 
                type="warning" 
                @click="setStatus(row, 0)"
                v-if="row.status !== 0"
              >
                隐藏
              </el-button>
              <el-popconfirm 
                title="确认删除该评论？" 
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
        <div class="batch-actions" v-if="selectedComments.length > 0">
          <span class="selected-info">已选择 {{ selectedComments.length }} 条评论</span>
          <el-button size="small" @click="batchApprove">批量通过</el-button>
          <el-button size="small" @click="batchHide">批量隐藏</el-button>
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
import { commentsApi } from '@/api/modules/comments'
import { usersApi } from '@/api/modules/users'
import { itemsApi } from '@/api/modules/items'
import { ElMessage } from 'element-plus'
import { Search, Refresh, User, Clock } from '@element-plus/icons-vue'
import { api } from '@/api/http'

const list = ref([])
const users = ref([])
const items = ref([])
const loading = ref(false)
const selectedComments = ref([])
const query = reactive({ page: 1, per_page: 10, search: '', status: undefined })
const pagination = reactive({ total: 0 })

function getUserName(userId) {
  if (!userId) return '匿名用户'
  const user = users.value.find(u => u.id === userId)
  return user?.username || user?.nickname || '匿名用户'
}

function getItemName(itemId) {
  if (!itemId) return '未知音乐'
  const item = items.value.find(i => i.id === itemId)
  return item?.name || '未知音乐'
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

async function fetchUsers() {
  try {
    const { data } = await usersApi.list({ per_page: 1000 })
    if (Array.isArray(data)) {
      users.value = data
    } else {
      users.value = data?.items || []
    }
  } catch (error) {
    console.error('获取用户列表失败:', error)
  }
}

async function fetchItems() {
  try {
    const { data } = await itemsApi.list({ per_page: 1000 })
    if (Array.isArray(data)) {
      items.value = data
    } else {
      items.value = data?.items || []
    }
  } catch (error) {
    console.error('获取音乐列表失败:', error)
  }
}

async function fetchList() {
  loading.value = true
  try {
    const { data } = await commentsApi.list(query)
    if (Array.isArray(data)) {
      list.value = data
      try {
        const statRes = await api.get('/admin/statistics')
        pagination.total = statRes?.data?.total_comments || data.length || 0
      } catch (e) {
        pagination.total = data.length || 0
      }
    } else {
      list.value = data?.items || []
      pagination.total = data?.total || 0
    }
  } catch (error) {
    ElMessage.error('获取评论列表失败')
    console.error('获取评论列表失败:', error)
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
  selectedComments.value = selection
}

async function setStatus(row, status) {
  try {
    await commentsApi.update(row.id, { ...row, status })
    ElMessage.success('状态更新成功')
    fetchList()
  } catch (error) {
    ElMessage.error('状态更新失败')
    console.error('状态更新失败:', error)
  }
}

async function onDelete(row) {
  try {
    await commentsApi.remove(row.id)
    ElMessage.success('删除成功')
    fetchList()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除评论失败:', error)
  }
}

function batchApprove() {
  ElMessage.info('当前不支持批量通过')
}

function batchHide() {
  ElMessage.info('当前不支持批量隐藏')
}

onMounted(() => {
  fetchUsers()
  fetchItems()
  fetchList()
})
</script>

<style scoped>
.comment-list {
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

.status-filter {
  width: 120px;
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

.comment-info {
  padding: 8px 0;
}

.comment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.user-avatar {
  border: 2px solid var(--app-border);
  transition: all 0.3s ease;
}

.username {
  font-weight: 600;
  color: var(--app-text);
  font-size: 14px;
}

.comment-rating {
  display: flex;
  align-items: center;
}

.comment-content {
  background: #f8fafc;
  padding: 12px;
  border-radius: 8px;
  border-left: 4px solid var(--app-primary);
  color: var(--app-text);
  font-size: 14px;
  line-height: 1.5;
  max-height: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}

.item-link {
  color: var(--app-primary);
  cursor: pointer;
}

.no-item {
  color: var(--app-text-light);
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
  flex-wrap: wrap;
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

:deep(.el-rate__icon) {
  color: #ff9900;
}
</style>
