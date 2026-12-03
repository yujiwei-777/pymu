<template>
  <div class="dashboard">
    <div class="page-header">
      <div>
        <h2 class="page-title">数据概览</h2>
        <p class="page-desc">音乐运营态势与核心指标</p>
      </div>
      <div class="page-actions">
        <el-button type="primary" :icon="Refresh" @click="refreshAll" :loading="loading">
          刷新数据
        </el-button>
      </div>
    </div>

    <el-row :gutter="20" class="stats-row">
      <el-col :span="6" v-for="(card, index) in statsCards" :key="card.key">
        <div class="stat-card" :class="`stat-card-${index + 1}`">
          <div class="stat-icon">
            <el-icon :size="32"><component :is="card.icon" /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-label">{{ card.label }}</div>
            <div class="stat-value">{{ formatStatValue(stat[card.key]) }}</div>
            <div class="stat-trend" v-if="card.trend !== null && card.trend !== undefined">
              <el-icon :size="12" class="trend-icon">
                <component :is="card.trend >= 0 ? ArrowUp : ArrowDown" />
              </el-icon>
              <span class="trend-text">{{ Math.abs(card.trend) }}%</span>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>

    <div class="content-section">
      <el-row :gutter="20">
        <el-col :span="16">
          <div class="card chart-card">
            <div class="card-header">
              <h3 class="card-title">
                <el-icon><TrendCharts /></el-icon>
                热门作品播放与收藏
              </h3>
              <el-button text size="small" @click="buildLineOption">更新图表</el-button>
            </div>
            <v-chart class="chart" :option="lineOption" autoresize />
          </div>
        </el-col>
        <el-col :span="8">
          <div class="card chart-card">
            <div class="card-header">
              <h3 class="card-title">
                <el-icon><PieChart /></el-icon>
                分类占比
              </h3>
              <el-button text size="small" @click="buildPieOption">更新图表</el-button>
            </div>
            <v-chart class="chart" :option="pieOption" autoresize />
          </div>
        </el-col>
      </el-row>

      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-header">
              <h3 class="card-title">
                <el-icon><Collection /></el-icon>
                热门作品点赞与评论
              </h3>
              <el-button text size="small" @click="buildBarOption">更新图表</el-button>
            </div>
            <v-chart class="chart" :option="barOption" autoresize />
          </div>
        </el-col>
        <el-col :span="12">
          <div class="card chart-card">
            <div class="card-header">
              <h3 class="card-title">
                <el-icon><Clock /></el-icon>
                系统状态
              </h3>
              <el-tag type="success" size="small">正常运行</el-tag>
            </div>
            <div class="status-grid">
              <div class="status-item" v-for="item in statusMetrics" :key="item.label">
                <div class="status-label">{{ item.label }}</div>
                <div class="status-value">{{ item.value }}</div>
              </div>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '@/api/http'
import { use, graphic } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart as EPieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, TitleComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { UserFilled, Headset, ChatDotSquare, MessageBox, Collection, Refresh, TrendCharts, PieChart, Clock, ArrowUp, ArrowDown } from '@element-plus/icons-vue'

use([CanvasRenderer, LineChart, BarChart, EPieChart, GridComponent, TooltipComponent, LegendComponent, TitleComponent])

const stat = ref({})
const loading = ref(false)
const currentTime = ref('')
let timeOffset = 0

const statsMeta = [
  { key: 'total_users', label: '总用户数', icon: UserFilled, color: '#3b82f6', trendType: 'users' },
  { key: 'total_items', label: '收录音乐', icon: Headset, color: '#10b981', trendType: 'items' },
  { key: 'total_comments', label: '乐评数量', icon: ChatDotSquare, color: '#f59e0b', trendType: 'comments' },
  { key: 'total_forum_posts', label: '社区帖子', icon: MessageBox, color: '#8b5cf6', trendType: 'forum' },
]

const statsCards = computed(() => statsMeta.map((meta) => ({
  ...meta,
  trend: calcTrend(meta.trendType)
})))

const lineOption = ref({})
const barOption = ref({})
const pieOption = ref({})

function formatStatValue(value) {
  if (typeof value !== 'number') return '-'
  if (value >= 10000) {
    return (value / 10000).toFixed(1) + 'w'
  } else if (value >= 1000) {
    return (value / 1000).toFixed(1) + 'k'
  }
  return value.toLocaleString()
}

function getPopularItemsData() {
  const items = Array.isArray(stat.value.popular_items) ? stat.value.popular_items : []
  const sorted = [...items].sort((a, b) => (b.view_count || 0) - (a.view_count || 0))
  if (sorted.length === 0) {
    return [
      { name: '暂无数据', view_count: 0, collect_count: 0, like_count: 0, comment_count: 0 }
    ]
  }
  return sorted
}

function getLatestMonthlyValue(key) {
  const monthly = stat.value.monthly_trend
  if (!monthly || !Array.isArray(monthly[key]) || !monthly[key].length) return null
  return monthly[key][monthly[key].length - 1]
}

function calcTrend(type) {
  switch (type) {
    case 'users':
      if (!stat.value.total_users) return null
      return Math.round(((stat.value.new_users_week || 0) / stat.value.total_users) * 100)
    case 'items': {
      const latest = getLatestMonthlyValue('new_items')
      if (!stat.value.total_items || latest === null) return null
      return Math.round((latest / stat.value.total_items) * 100)
    }
    case 'comments': {
      const latest = getLatestMonthlyValue('new_comments')
      if (!stat.value.total_comments || latest === null) return null
      return Math.round((latest / stat.value.total_comments) * 100)
    }
    case 'forum':
      if (!stat.value.total_users || stat.value.active_users_today === undefined) return null
      return Math.round(((stat.value.active_users_today || 0) / stat.value.total_users) * 100)
    default:
      return null
  }
}

async function fetchStat() {
  loading.value = true
  try {
    const { data } = await api.get('/admin/statistics')
    stat.value = data || {}
    syncServerTime(stat.value.server_time)
  } catch (error) {
    console.error('获取统计数据失败:', error)
  } finally {
    loading.value = false
  }
}

async function refreshAll() {
  await fetchStat()
  buildCharts()
}

function buildCharts() {
  buildLineOption()
  buildPieOption()
  buildBarOption()
}

function buildLineOption() {
  const popularItems = getPopularItemsData()
  const labels = popularItems.map((item, index) => item.name || `作品${index + 1}`)
  const plays = popularItems.map((item) => item.view_count || 0)
  const collects = popularItems.map((item) => item.collect_count || 0)

  lineOption.value = {
    textStyle: { color: '#5b6382', fontFamily: 'Inter' },
    tooltip: { trigger: 'axis' },
    legend: { data: ['播放量', '收藏量'], right: 10 },
    grid: { left: '2%', right: '3%', bottom: '6%', top: '12%', containLabel: true },
    xAxis: { type: 'category', boundaryGap: false, data: labels, axisLine: { lineStyle: { color: '#c7ccff' } } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#c7ccff' } }, splitLine: { lineStyle: { color: 'rgba(124,58,237,0.15)' } } },
    series: [
      {
        name: '播放量',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        lineStyle: { width: 3, color: '#7c3aed' },
        itemStyle: { color: '#7c3aed' },
        areaStyle: {
          opacity: 0.2,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(124,58,237,0.35)' },
            { offset: 1, color: 'rgba(124,58,237,0.05)' }
          ])
        },
        data: plays
      },
      {
        name: '收藏量',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        lineStyle: { width: 3, color: '#0ea5e9' },
        itemStyle: { color: '#0ea5e9' },
        areaStyle: {
          opacity: 0.18,
          color: new graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(14,165,233,0.35)' },
            { offset: 1, color: 'rgba(14,165,233,0.05)' }
          ])
        },
        data: collects
      }
    ]
  }
}

function buildPieOption() {
  const categories = stat.value.category_distribution || stat.value.popular_categories || []
  const data = categories.map((cat) => ({
    name: cat.name || '未命名',
    value: typeof cat.item_count === 'number'
      ? cat.item_count
      : (typeof cat.count === 'number' ? cat.count : 0)
  }))

  pieOption.value = {
    tooltip: { trigger: 'item' },
    legend: { bottom: 0 },
    series: [
      {
        name: '分类占比',
        type: 'pie',
        radius: ['38%', '64%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: false,
        itemStyle: { borderRadius: 14, borderColor: '#fff', borderWidth: 2 },
        label: { formatter: '{b}\n{d}%' },
        data,
        color: ['#7c3aed', '#0ea5e9', '#f472b6', '#10b981', '#f59e0b']
      }
    ]
  }
}

function buildBarOption() {
  const popularItems = getPopularItemsData()
  const labels = popularItems.map((item, index) => item.name || `作品${index + 1}`)
  const likes = popularItems.map((item) => item.like_count || 0)
  const comments = popularItems.map((item) => item.comment_count || 0)

  barOption.value = {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['点赞数', '评论数'] },
    grid: { left: '3%', right: '3%', bottom: '6%', containLabel: true },
    xAxis: { type: 'category', data: labels, axisLine: { lineStyle: { color: '#c7ccff' } } },
    yAxis: { type: 'value', axisLine: { lineStyle: { color: '#c7ccff' } }, splitLine: { lineStyle: { color: 'rgba(124,58,237,0.1)' } } },
    series: [
      { name: '点赞数', type: 'bar', data: likes, barWidth: 18, itemStyle: { color: '#7c3aed', borderRadius: [6, 6, 0, 0] } },
      { name: '评论数', type: 'bar', data: comments, barWidth: 18, itemStyle: { color: '#0ea5e9', borderRadius: [6, 6, 0, 0] } }
    ]
  }
}

function syncServerTime(serverTime) {
  if (!serverTime) {
    timeOffset = 0
    return
  }
  const serverMs = new Date(serverTime).getTime()
  if (Number.isNaN(serverMs)) {
    timeOffset = 0
    return
  }
  timeOffset = serverMs - Date.now()
  updateCurrentTime()
}

function updateCurrentTime() {
  const now = new Date(Date.now() + timeOffset)
  currentTime.value = now.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

const statusMetrics = computed(() => [
  { label: '服务器时间', value: currentTime.value || '-' },
  { label: '今日新增用户', value: formatStatValue(stat.value.new_users_today) },
  { label: '本周新增用户', value: formatStatValue(stat.value.new_users_week) },
  { label: '本月新增用户', value: formatStatValue(stat.value.new_users_month) },
  { label: '今日活跃用户', value: formatStatValue(stat.value.active_users_today) },
  { label: '行为记录总数', value: formatStatValue(stat.value.total_behaviors) }
])

let timeInterval = null

onMounted(() => {
  refreshAll()
  updateCurrentTime()
  timeInterval = setInterval(updateCurrentTime, 1000)
})

onUnmounted(() => {
  if (timeInterval) clearInterval(timeInterval)
})
</script>

<style scoped>
.dashboard {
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

.stats-row {
  margin-bottom: 24px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 16px;
  background: linear-gradient(135deg, #fff 0%, #f8fafc 100%);
  border-radius: 16px;
  padding: 24px;
  box-shadow: var(--app-shadow);
  border: 1px solid var(--app-border);
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
  animation: slideInUp 0.6s ease-out;
  animation-fill-mode: both;
}

.stat-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(90deg, var(--app-primary) 0%, var(--app-primary-light) 100%);
}

.stat-card-1 { animation-delay: 0.1s; }
.stat-card-2 { animation-delay: 0.2s; }
.stat-card-3 { animation-delay: 0.3s; }
.stat-card-4 { animation-delay: 0.4s; }

@keyframes slideInUp {
  from { opacity: 0; transform: translateY(30px); }
  to { opacity: 1; transform: translateY(0); }
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--app-shadow-md);
}

.stat-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, var(--app-primary-light) 0%, var(--app-primary) 100%);
  border-radius: 16px;
  color: #fff;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3);
}

.stat-content {
  flex: 1;
}

.stat-label {
  font-size: 14px;
  color: var(--app-text-light);
  margin-bottom: 4px;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: var(--app-text);
  margin-bottom: 4px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--app-success);
}

.trend-icon {
  color: inherit;
}

.content-section {
  margin-bottom: 24px;
}

.chart-card {
  height: 420px;
  display: flex;
  flex-direction: column;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--app-border);
  margin-bottom: 12px;
}

.card-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--app-text);
  display: flex;
  align-items: center;
  gap: 8px;
}

.chart {
  flex: 1;
  min-height: 320px;
}

.status-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.status-item {
  padding: 14px;
  background: var(--app-bg-secondary);
  border-radius: 12px;
  border: 1px solid var(--app-border);
}

.status-label {
  font-size: 12px;
  color: var(--app-text-light);
  margin-bottom: 8px;
}

.status-value {
  font-size: 16px;
  font-weight: 600;
  color: var(--app-text);
}

@media (max-width: 1024px) {
  .chart-card {
    height: auto;
  }

  .chart {
    min-height: 260px;
  }
}
</style>
