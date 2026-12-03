<template>
  <el-container class="app-layout">
    <el-aside width="260px" class="aside">
      <div class="logo">
        <div class="logo-icon">
          <el-icon :size="24"><Headset /></el-icon>
        </div>
        <div class="logo-text">
          <div class="logo-title">音乐推荐系统</div>
          <div class="logo-subtitle">Music Admin</div>
        </div>
      </div>
      <NavMenu />
    </el-aside>
    <el-container class="main-container">
      <el-header class="header">
        <div class="breadcrumb">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item>音乐管理端</el-breadcrumb-item>
            <el-breadcrumb-item>{{ getCurrentPageTitle() }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-actions">
          <el-button text class="notification-btn">
            <el-icon :size="20"><Bell /></el-icon>
          </el-button>
          <el-dropdown class="user-dropdown" @command="handleCommand">
            <div class="user-info">
              <el-avatar :size="32" :src="getUserAvatar()">
                <el-icon><User /></el-icon>
              </el-avatar>
              <span class="username">{{ auth.user?.username || 'Admin' }}</span>
              <el-icon class="dropdown-icon"><CaretBottom /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="dashboard">
                  <el-icon><Platform /></el-icon>仪表板
                </el-dropdown-item>
                <el-dropdown-item divided command="logout" class="logout-item">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main">
        <transition name="fade" mode="out-in">
          <router-view />
        </transition>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import NavMenu from '@/components/nav-menu.vue'
import { useAuthStore } from '@/stores/auth'
import { useRouter, useRoute } from 'vue-router'
import { Platform, User, Bell, CaretBottom, SwitchButton, Headset } from '@element-plus/icons-vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

async function handleCommand(command) {
  if (command === 'logout') {
    await onLogout()
  } else if (command === 'dashboard') {
    goDashboard()
  }
}

async function onLogout() {
  await auth.logout()
  router.replace({ name: 'login' })
}

function goDashboard() {
  router.push('/app/dashboard')
}

function getUserAvatar() {
  return auth.user?.avatar || ''
}

function getCurrentPageTitle() {
  const path = route.path
  const titleMap = {
    '/app/dashboard': '音乐数据概览',
    '/app/users': '用户管理',
    '/app/categories': '音乐分类',
    '/app/items': '音乐管理',
    '/app/comments': '乐评管理',
    '/app/forum/posts': '社区管理',
    '/app/banners': '轮播图管理',
    '/app/configs': '系统配置'
  }
  
  for (const [key, title] of Object.entries(titleMap)) {
    if (path.startsWith(key)) {
      return title
    }
  }
  
  return '音乐后台'
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
  background: var(--app-bg);
}

.aside {
  background: radial-gradient(circle at 20% 20%, rgba(124, 58, 237, 0.35), rgba(14, 165, 233, 0.45)),
    linear-gradient(180deg, #0f172a 0%, #1f1139 80%);
  color: #fff;
  display: flex;
  flex-direction: column;
  box-shadow: var(--app-shadow-md);
  position: relative;
  overflow: hidden;
}

.logo {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 28px 22px 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  background: linear-gradient(120deg, rgba(255, 255, 255, 0.06), rgba(124, 58, 237, 0.15));
}

.logo-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  background: linear-gradient(135deg, #7c3aed 0%, #14b8a6 100%);
  border-radius: 14px;
  color: #fff;
  box-shadow: 0 12px 24px rgba(124, 58, 237, 0.35);
}

.logo-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.logo-title {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.6px;
}

.logo-subtitle {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.75);
  letter-spacing: 1px;
  text-transform: uppercase;
}

.main-container {
  display: flex;
  flex-direction: column;
}

.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #fff;
  border-bottom: 1px solid var(--app-border);
  box-shadow: 0 10px 25px rgba(124, 58, 237, 0.08);
  height: 64px;
}

.breadcrumb {
  flex: 1;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.notification-btn {
  color: var(--app-primary);
  transition: color 0.3s ease;
  background: rgba(124, 58, 237, 0.08);
  border-radius: 12px;
  padding: 8px 10px;
}

.notification-btn:hover {
  color: #fff;
  background: var(--app-primary);
}

.user-dropdown {
  cursor: pointer;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border-radius: 14px;
  transition: all 0.3s ease;
  background: rgba(124, 58, 237, 0.06);
  border: 1px solid rgba(124, 58, 237, 0.15);
}

.user-info:hover {
  background: rgba(124, 58, 237, 0.12);
  transform: translateY(-1px);
}

.username {
  font-size: 14px;
  font-weight: 500;
  color: var(--app-text);
}

.dropdown-icon {
  color: var(--app-text-light);
  font-size: 12px;
}

.main {
  background: var(--app-bg);
  padding: 24px;
  overflow-y: auto;
  flex: 1;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.9), rgba(238, 242, 255, 0.9));
  position: relative;
}

.logout-item {
  color: var(--app-error) !important;
}

:deep(.el-breadcrumb) {
  font-size: 14px;
}

:deep(.el-breadcrumb__inner) {
  color: var(--app-text-light);
  font-weight: 400;
}

:deep(.el-breadcrumb__inner.is-link) {
  color: var(--app-primary);
}

.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from, .fade-leave-to {
  opacity: 0;
}
</style>
