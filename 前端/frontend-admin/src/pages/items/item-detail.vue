<template>
  <div class="item-detail">
    <div class="page-header">
      <div>
        <el-button type="default" :icon="ArrowLeft" @click="$router.go(-1)">
          返回
        </el-button>
      </div>
      <div class="page-actions">
        <el-button 
          type="primary" 
          :icon="Edit"
          @click="$router.push(`/app/items/${route.params.id}/edit`)"
        >
          编辑音乐
        </el-button>
        <el-popconfirm 
          title="确认删除该音乐？" 
          @confirm="onDelete"
          width="200"
        >
          <template #reference>
            <el-button type="danger" :icon="Delete">删除音乐</el-button>
          </template>
        </el-popconfirm>
      </div>
    </div>

    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="8" animated />
    </div>

    <div v-else-if="item" class="detail-content">
      <!-- 基本信息卡片 -->
      <div class="card info-card">
        <div class="card-body">
          <div class="item-header">
            <div class="item-cover">
              <el-image 
                :src="img(item.cover_image)" 
                class="cover-image"
                fit="cover"
                :preview-src-list="[img(item.cover_image)]"
              >
                <template #error>
                  <div class="image-slot">
                    <el-icon><Picture /></el-icon>
                    <span>暂无图片</span>
                  </div>
                </template>
              </el-image>
            </div>
            <div class="item-info">
              <h1 class="item-title">{{ item.name }}</h1>
              <div class="item-meta">
                <div class="meta-item">
                  <span class="meta-label">分类：</span>
                  <el-tag type="primary">{{ getCategoryName(item.category_id) || '未分类' }}</el-tag>
                </div>
                <div class="meta-item">
                  <span class="meta-label">状态：</span>
                  <el-tag :type="item.status === 1 ? 'success' : 'info'">
                    {{ item.status === 1 ? '上架' : '下架' }}
                  </el-tag>
                </div>
                <div class="meta-item">
                  <span class="meta-label">价格：</span>
                  <span class="price">¥{{ item.price }}</span>
                </div>
                <div class="meta-item">
                  <span class="meta-label">创建时间：</span>
                  <span>{{ formatDate(item.created_at) }}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="item-summary" v-if="item.summary">
            <h3 class="section-title">音乐简介</h3>
            <p class="summary-text">{{ item.summary }}</p>
          </div>
        </div>
      </div>

      <!-- 统计数据卡片 -->
      <div class="card stats-card">
        <div class="card-header">
          <h3 class="card-title">数据统计</h3>
        </div>
        <div class="card-body">
          <div class="stats-grid">
            <div class="stat-item">
              <div class="stat-icon view">
                <el-icon><View /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.view_count || 0 }}</div>
                <div class="stat-label">浏览量</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon like">
                <el-icon><StarFilled /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.like_count || 0 }}</div>
                <div class="stat-label">点赞数</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon collect">
                <el-icon><Star /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.collect_count || 0 }}</div>
                <div class="stat-label">收藏数</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon comment">
                <el-icon><ChatDotRound /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.comment_count || 0 }}</div>
                <div class="stat-label">评论数</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon rating">
                <el-icon><Trophy /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.avg_rating || '0.0' }}</div>
                <div class="stat-label">平均评分</div>
              </div>
            </div>
            <div class="stat-item">
              <div class="stat-icon hot">
                <el-icon><Sunny /></el-icon>
              </div>
              <div class="stat-info">
                <div class="stat-value">{{ item.hot_score ? item.hot_score.toFixed(1) : '0.0' }}</div>
                <div class="stat-label">热度分数</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 详细内容卡片 -->
      <div class="card content-card" v-if="item.detail">
        <div class="card-header">
          <h3 class="card-title">详细信息</h3>
        </div>
        <div class="card-body">
          <div class="detail-content" v-html="DOMPurify.sanitize(item.detail || '', { USE_PROFILES: { html: true } })"></div>
        </div>
      </div>
    </div>

    <div v-else class="empty-state">
      <el-empty description="音乐不存在或已被删除" />
    </div>
  </div>
</template>

<script setup>
import DOMPurify from 'dompurify'
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { itemsApi } from '@/api/modules/items'
import { categoriesApi } from '@/api/modules/categories'
import { ElMessage } from 'element-plus'
import { resolveFileUrl } from '@/utils/file'
import { 
  ArrowLeft, 
  Edit, 
  Delete, 
  Picture, 
  View, 
  StarFilled, 
  Star, 
  ChatDotRound, 
  Trophy,
  Sunny
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const item = ref(null)
const categories = ref([])
const loading = ref(false)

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

async function fetchItem() {
  loading.value = true
  try {
    const { data } = await itemsApi.get(route.params.id)
    item.value = data
  } catch (error) {
    ElMessage.error('获取音乐详情失败')
    console.error('获取音乐详情失败:', error)
  } finally {
    loading.value = false
  }
}

async function onDelete() {
  try {
    await itemsApi.remove(route.params.id)
    ElMessage.success('删除成功')
    router.push('/app/items')
  } catch (error) {
    ElMessage.error('删除失败')
    console.error('删除音乐失败:', error)
  }
}

onMounted(() => {
  fetchCategories()
  fetchItem()
})
</script>

<style scoped>
.item-detail {
  animation: fadeIn 0.6s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.page-actions {
  display: flex;
  gap: 12px;
}

.loading-container {
  padding: 24px;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.card {
  background: #fff;
  border-radius: 12px;
  border: 1px solid var(--app-border);
  overflow: hidden;
}

.card-header {
  padding: 20px 24px;
  border-bottom: 1px solid var(--app-border);
  background: #fafbfc;
}

.card-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: var(--app-text);
}

.card-body {
  padding: 24px;
}

.item-header {
  display: flex;
  gap: 24px;
  margin-bottom: 32px;
}

.item-cover {
  flex-shrink: 0;
}

.cover-image {
  width: 200px;
  height: 280px;
  border-radius: 12px;
  border: 2px solid var(--app-border);
}

.image-slot {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  color: #909399;
}

.image-slot .el-icon {
  font-size: 30px;
  margin-bottom: 8px;
}

.item-info {
  flex: 1;
  min-width: 0;
}

.item-title {
  margin: 0 0 24px 0;
  font-size: 32px;
  font-weight: 700;
  color: var(--app-text);
  line-height: 1.2;
}

.item-meta {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.meta-label {
  font-weight: 600;
  color: var(--app-text-light);
  min-width: 80px;
}

.price {
  font-size: 20px;
  font-weight: 700;
  color: #f56c6c;
}

.section-title {
  margin: 0 0 16px 0;
  font-size: 20px;
  font-weight: 600;
  color: var(--app-text);
}

.summary-text {
  margin: 0;
  line-height: 1.6;
  color: var(--app-text-light);
  font-size: 16px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 24px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 12px;
  border: 1px solid var(--app-border);
}

.stat-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  color: #fff;
  font-size: 20px;
}

.stat-icon.view { background: linear-gradient(45deg, #409eff, #66b3ff); }
.stat-icon.like { background: linear-gradient(45deg, #f56c6c, #ff8a8a); }
.stat-icon.collect { background: linear-gradient(45deg, #e6a23c, #ffcc66); }
.stat-icon.comment { background: linear-gradient(45deg, #67c23a, #85d963); }
.stat-icon.rating { background: linear-gradient(45deg, #909399, #b3b6bb); }
.stat-icon.hot { background: linear-gradient(45deg, #ff6b35, #ff8e53); }

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--app-text);
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: var(--app-text-light);
}

.detail-content :deep(h1),
.detail-content :deep(h2),
.detail-content :deep(h3),
.detail-content :deep(h4),
.detail-content :deep(h5),
.detail-content :deep(h6) {
  color: var(--app-text);
  margin-top: 24px;
  margin-bottom: 12px;
}

.detail-content :deep(p) {
  line-height: 1.6;
  margin-bottom: 16px;
  color: var(--app-text-light);
}

.detail-content :deep(ul),
.detail-content :deep(ol) {
  padding-left: 24px;
  margin-bottom: 16px;
}

.detail-content :deep(li) {
  line-height: 1.6;
  margin-bottom: 8px;
  color: var(--app-text-light);
}

.empty-state {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 400px;
}

@media (max-width: 768px) {
  .item-header {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
  
  .cover-image {
    width: 160px;
    height: 224px;
  }
  
  .item-title {
    font-size: 24px;
  }
  
  .stats-grid {
    grid-template-columns: 1fr;
  }
  
  .page-header {
    flex-direction: column;
    gap: 16px;
    align-items: stretch;
  }
  
  .page-actions {
    justify-content: center;
  }
}
</style>
