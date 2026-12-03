<template>
  <div class="forum-list">
    <div class="page-header">
      <div>
        <h2 class="page-title">论坛管理</h2>
        <p class="page-desc">管理论坛帖子内容和状态</p>
      </div>
      <div class="page-actions">
        <el-input 
          v-model="query.search" 
          placeholder="搜索帖子标题/用户" 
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
          <el-option label="正常" :value="1" />
          <el-option label="隐藏" :value="0" />
        </el-select>
      </div>
    </div>

    <div class="card table-card">
      <div class="card-header">
        <div class="table-info">
          <span class="total-count">共 {{ pagination.total || 0 }} 个帖子</span>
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
        
        <el-table-column label="帖子信息" min-width="300">
          <template #default="{ row }">
            <div class="post-info">
              <div class="post-header">
                <div class="post-title">{{ row.title }}</div>
                <div class="post-meta">
                  <el-tag size="small" type="info">{{ row.category || '未分类' }}</el-tag>
                  <span class="author">by {{ row.author?.username || '匿名用户' }}</span>
                </div>
              </div>
              <div class="post-content" v-if="row.content">
                {{ row.content.substring(0, 100) }}{{ row.content.length > 100 ? '...' : '' }}
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="数据统计" min-width="160">
          <template #default="{ row }">
            <div class="stats-info">
              <div class="stat-item">
                <el-icon color="#409eff"><View /></el-icon>
                <span>浏览: {{ row.view_count || 0 }}</span>
              </div>
              <div class="stat-item">
                <el-icon color="#67c23a"><ChatDotRound /></el-icon>
                <span>回复: {{ row.reply_count || 0 }}</span>
              </div>
              <div class="stat-item">
                <el-icon color="#e6a23c"><Star /></el-icon>
                <span>点赞: {{ row.like_count || 0 }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag 
              :type="row.status === 1 ? 'success' : 'warning'" 
              size="small"
              class="status-tag"
            >
              {{ row.status === 1 ? '正常' : '隐藏' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="发布时间" width="160">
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
                @click="$router.push(`/app/forum/posts/${row.id}`)"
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
                显示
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
                title="确认删除该帖子？" 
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
        <div class="batch-actions" v-if="selectedPosts.length > 0">
          <span class="selected-info">已选择 {{ selectedPosts.length }} 个帖子</span>
          <el-button size="small" @click="batchShow">批量显示</el-button>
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
import { forumApi } from '@/api/modules/forum'
import { ElMessage } from 'element-plus'
import { Search, Refresh, View, ChatDotRound, Star, Clock } from '@element-plus/icons-vue'
import { api } from '@/api/http'

const list = ref([])
const loading = ref(false)
const selectedPosts = ref([])
const query = reactive({ page: 1, per_page: 10, search: '', status: undefined })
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
    const { data } = await forumApi.posts(query)
    if (Array.isArray(data)) {
      list.value = data
      try {
        const statRes = await api.get('/admin/statistics')
        pagination.total = statRes?.data?.total_forum_posts || data.length || 0
      } catch (e) {
        pagination.total = data.length || 0
      }
    } else {
      list.value = data?.posts || data?.items || []
      pagination.total = data?.total || 0
    }
  } catch (error) {
    ElMessage.error('获取帖子列表失败')
    console.error('获取帖子列表失败:', error)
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
  selectedPosts.value = selection
}

async function setStatus(row, status) {
  try {
    await forumApi.updatePost(row.id, { ...row, status })
    ElMessage.success('状态更新成功')
    fetchList()
  } catch (error) {
    ElMessage.error('状态更新失败')
    console.error('状态更新失败:', error)
  }
}

async function onDelete(row) {
  try {
    await forumApi.removePost(row.id)
    ElMessage.success('删除成功')
    fetchList()
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除帖子失败:', error)
  }
}

function batchShow() {
  ElMessage.info('当前不支持批量显示')
}

function batchHide() {
  ElMessage.info('当前不支持批量隐藏')
}

onMounted(fetchList)
</script>

<style scoped>
.forum-list {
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

.post-info {
  padding: 8px 0;
}

.post-header {
  margin-bottom: 8px;
}

.post-title {
  font-weight: 600;
  color: var(--app-text);
  font-size: 15px;
  margin-bottom: 6px;
  line-height: 1.4;
  cursor: pointer;
  transition: color 0.3s ease;
}

.post-title:hover {
  color: var(--app-primary);
}

.post-meta {
  display: flex;
  align-items: center;
  gap: 12px;
}

.author {
  font-size: 13px;
  color: var(--app-text-light);
}

.post-content {
  background: #f8fafc;
  padding: 10px 12px;
  border-radius: 6px;
  border-left: 3px solid var(--app-primary);
  color: var(--app-text-light);
  font-size: 13px;
  line-height: 1.5;
  margin-top: 8px;
}

.stats-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--app-text-light);
}

.stat-item span {
  font-weight: 500;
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
</style>
