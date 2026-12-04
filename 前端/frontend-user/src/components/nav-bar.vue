<template>
  <header class="nav sonic-nav">
    <div class="container masthead">
      <div class="brand" @click="$router.push('/')">
        <div class="disc">
          <div class="disc-hole"></div>
        </div>
        <div class="titles">
          <div class="eyebrow">Sonic Picks</div>
          <div class="title">{{ title }}</div>
          <div class="subtitle">{{ quote }}</div>
        </div>
      </div>
      <div class="actions">
        <template v-if="user.isAuthed">
          <el-dropdown>
            <span class="user">
              <el-avatar :size="40" :src="avatarUrl" />
              <span class="name">{{ user.profile?.nickname || user.profile?.username || '乐迷' }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="$router.push('/profile')">个人中心</el-dropdown-item>
                <el-dropdown-item @click="$router.push('/collections')">我的收藏</el-dropdown-item>
                <el-dropdown-item divided @click="onLogout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
        <template v-else>
          <el-button link type="primary" @click="$router.push('/login')">登录</el-button>
          <el-button type="primary" @click="$router.push('/register')">注册</el-button>
        </template>
      </div>
    </div>

    <div class="container rail">
      <!-- 新增滚动容器包裹menu-panel -->
      <div class="menu-scroll-wrapper">
        <div class="menu-panel">
          <el-menu mode="horizontal" :default-active="active" :ellipsis="false" @select="onMenuSelect">
            <el-menu-item index="/">首页</el-menu-item>
            <el-menu-item index="/items">音乐库</el-menu-item>
            <el-menu-item index="/recommend">为你推荐</el-menu-item>
            <el-menu-item index="/forum">音乐社区</el-menu-item>
            <el-menu-item index="/ai-audio-analysis">AI音频分析</el-menu-item>
            <!-- 新增：音频分离菜单项 -->
            <el-menu-item index="/audio-separate">音频分离</el-menu-item>
            <el-menu-item index="/collections" v-if="user.isAuthed">我的收藏</el-menu-item>
            <el-menu-item index="/profile">个人信息</el-menu-item>
            <el-menu-item index="/about">关于</el-menu-item>
            <el-menu-item index="/static/admin/index.html">管理后台</el-menu-item>
          </el-menu>
        </div>
      </div>
      <div class="search-panel">
        <div class="search-title">立即开听</div>
        <el-autocomplete
          v-model="keyword"
          :fetch-suggestions="querySearch"
          placeholder="搜索歌曲、专辑或音乐人..."
          clearable
          value-key="name"
          size="large"
          @keyup.enter="onSearch"
          @select="onSelect"
          style="width:100%"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
          <template #suffix>
            <el-button link type="primary" @click="onSearch">搜索</el-button>
          </template>
        </el-autocomplete>
      </div>
    </div>
  </header>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { assetUrl } from '../api/http'
import { ArrowDown, Search } from '@element-plus/icons-vue'
import { searchItems } from '../api/items'

const title = import.meta.env.VITE_APP_TITLE || '音乐推荐系统（用户端）'
const quotes = [
  '让节奏点亮你的今天。',
  '一首歌的力量，值得被循环。',
  '用播放键记录心跳的频率。',
  '旋律会替你说话。',
  '拾起耳机，遇见同频的人。'
]
const today = new Date()
const quote = quotes[(Math.floor((today - new Date(today.getFullYear(),0,0)) / 86400000)) % quotes.length]

const route = useRoute()
const router = useRouter()
const user = useUserStore()
const active = computed(() => {
  if (route.path.startsWith('/items')) return '/items'
  if (route.path.startsWith('/forum')) return '/forum'
  // 新增：匹配音频分离页面的激活状态
  if (route.path.startsWith('/audio-separate')) return '/audio-separate'
  return route.path
})
const keyword = ref('')
watch(() => route.query.keyword, (v) => {
  keyword.value = typeof v === 'string' ? v : ''
}, { immediate: true })

const avatarUrl = computed(() => assetUrl(user.profile?.avatar || ''))

function onSearch() {
  router.push({ path: '/items', query: { keyword: keyword.value.trim() || undefined } })
}
async function querySearch(queryString, cb) {
  if (!queryString?.trim()) return cb([])
  try {
    const { data } = await searchItems({ q: queryString, page: 1, per_page: 10 })
    const items = data?.results || data?.items || []
    cb(items)
  } catch { cb([]) }
}
function onSelect(item) { if (item?.id) router.push(`/items/${item.id}`) }
function onLogout() {
  user.logout()
  router.push('/login')
}
function onMenuSelect(index) {
  if (typeof index === 'string' && index.startsWith('/static/')) {
    window.open(index, '_blank')
  } else if (typeof index === 'string') {
    router.push(index)
  }
}
</script>

<style scoped>
.sonic-nav {
  position: static;
  background: linear-gradient(180deg, rgba(12, 19, 37, 0.95) 0%, rgba(9, 15, 28, 0.94) 100%);
  box-shadow: 0 12px 28px rgba(0, 0, 0, 0.36);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.masthead {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 18px;
  align-items: center;
  padding: 18px 0 14px;
}
.brand {
  display: flex;
  align-items: center;
  gap: 16px;
  cursor: pointer;
}
.disc {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: radial-gradient(circle at 30% 30%, rgba(255, 255, 255, 0.18), rgba(255, 255, 255, 0) 45%),
    conic-gradient(from 40deg, rgba(16, 192, 181, 0.6), rgba(243, 178, 76, 0.8), rgba(16, 192, 181, 0.4));
  position: relative;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  display: grid;
  place-items: center;
  border: 1px solid rgba(255, 255, 255, 0.12);
}
.disc-hole {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #0b1220;
  box-shadow: inset 0 0 0 3px rgba(255, 255, 255, 0.3);
}
.titles .eyebrow {
  text-transform: uppercase;
  letter-spacing: 2px;
  color: var(--theme-muted);
  font-size: 12px;
  margin-bottom: 4px;
}
.titles .title {
  font-size: 26px;
  font-weight: 900;
  color: #fff;
}
.titles .subtitle {
  color: var(--theme-muted);
  font-size: 13px;
  margin-top: 4px;
  font-family: "Sora", "Space Grotesk", "Segoe UI", system-ui, sans-serif;
}
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.04);
  border-radius: 999px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.08);
}
.name { color: var(--theme-text); font-weight: 700; }

.rail {
  display: grid;
  grid-template-columns: 2fr 1.1fr;
  gap: 16px;
  align-items: center;
  padding: 0 0 16px;
}

/* 新增：菜单滚动容器样式 */
.menu-scroll-wrapper {
  width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  /* 隐藏滚动条 - 各浏览器兼容 */
  scrollbar-width: none; /* Firefox */
  -ms-overflow-style: none; /* IE/Edge */
}
/* 隐藏Chrome/Safari滚动条 */
.menu-scroll-wrapper::-webkit-scrollbar {
  display: none;
}

.menu-panel, .search-panel {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.06);
  border-radius: 14px;
  padding: 10px 12px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.02);
}
.search-panel {
  display: grid;
  gap: 8px;
  align-self: stretch;
}
.search-title {
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 1.6px;
  color: var(--theme-muted);
}

/* Enlarge Element Plus horizontal menu locally */
:deep(.el-menu--horizontal) {
  --el-menu-horizontal-height: 60px;
  background: transparent;
  border-bottom: none;
  /* 修改：取消换行，改为inline-flex确保横向排列 */
  display: inline-flex;
  flex-wrap: nowrap;
  gap: 4px;
}
:deep(.el-menu--horizontal > .el-menu-item) {
  font-weight: 800;
  font-size: 15px;
  padding: 0 16px;
  color: #e5ecf5;
  border-radius: 12px;
  margin-right: 0;
  transition: all .2s ease;
  /* 新增：禁止菜单项文字换行 */
  white-space: nowrap;
}
:deep(.el-menu--horizontal > .el-menu-item:hover) {
  background: rgba(16, 192, 181, 0.08);
}
:deep(.el-menu--horizontal > .el-menu-item.is-active) {
  color: #0ff2e6 !important;
  background: linear-gradient(135deg, rgba(16, 192, 181, 0.22), rgba(243, 178, 76, 0.18)) !important;
  box-shadow: 0 2px 12px rgba(16, 192, 181, 0.16) inset;
}

@media (max-width: 1024px) {
  .masthead { grid-template-columns: 1fr; padding: 14px 0; }
  .rail { grid-template-columns: 1fr; }
  .menu-panel, .search-panel { padding: 10px; }
}

@media (max-width: 640px) {
  :deep(.el-menu--horizontal > .el-menu-item) { padding: 0 12px; font-size: 14px; }
  .titles .title { font-size: 22px; }
}
</style>