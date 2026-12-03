<template>
  <div class="nav-menu-wrapper">
    <el-menu
      background-color="transparent"
      text-color="rgba(255, 255, 255, 0.82)"
      active-text-color="#ffffff"
      class="nav-menu"
      router
      unique-opened
    >
      <el-menu-item index="/app/dashboard" class="menu-item">
        <div class="menu-item-content">
          <div class="menu-icon">
            <el-icon><Platform /></el-icon>
          </div>
          <span class="menu-text">音乐驾驶舱</span>
        </div>
      </el-menu-item>

      <el-sub-menu index="users" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><UserFilled /></el-icon>
            </div>
            <span class="menu-text">用户管理</span>
          </div>
        </template>
        <el-menu-item index="/app/users" class="sub-menu-item">用户列表</el-menu-item>
        <el-menu-item index="/app/users/create" class="sub-menu-item">新增用户</el-menu-item>
      </el-sub-menu>

      <el-sub-menu index="categories" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><Collection /></el-icon>
            </div>
            <span class="menu-text">音乐分类</span>
          </div>
        </template>
        <el-menu-item index="/app/categories" class="sub-menu-item">分类列表</el-menu-item>
        <el-menu-item index="/app/categories/create" class="sub-menu-item">新增分类</el-menu-item>
      </el-sub-menu>

      <el-sub-menu index="items" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><Headset /></el-icon>
            </div>
            <span class="menu-text">音乐管理</span>
          </div>
        </template>
        <el-menu-item index="/app/items" class="sub-menu-item">音乐列表</el-menu-item>
        <el-menu-item index="/app/items/create" class="sub-menu-item">新增音乐</el-menu-item>
      </el-sub-menu>

      <el-menu-item index="/app/comments" class="menu-item">
        <div class="menu-item-content">
          <div class="menu-icon">
            <el-icon><ChatDotSquare /></el-icon>
          </div>
          <span class="menu-text">乐评管理</span>
        </div>
      </el-menu-item>

      <el-sub-menu index="forum" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><MessageBox /></el-icon>
            </div>
            <span class="menu-text">社区管理</span>
          </div>
        </template>
        <el-menu-item index="/app/forum/posts" class="sub-menu-item">帖子管理</el-menu-item>
      </el-sub-menu>

      <el-sub-menu index="banners" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><PictureFilled /></el-icon>
            </div>
            <span class="menu-text">轮播图管理</span>
          </div>
        </template>
        <el-menu-item index="/app/banners" class="sub-menu-item">轮播图列表</el-menu-item>
        <el-menu-item index="/app/banners/create" class="sub-menu-item">新增轮播图</el-menu-item>
      </el-sub-menu>

      <el-sub-menu index="configs" class="sub-menu">
        <template #title>
          <div class="menu-item-content">
            <div class="menu-icon">
              <el-icon><Setting /></el-icon>
            </div>
            <span class="menu-text">系统配置</span>
          </div>
        </template>
        <el-menu-item index="/app/configs" class="sub-menu-item">配置列表</el-menu-item>
        <el-menu-item index="/app/configs/create" class="sub-menu-item">新增配置</el-menu-item>
      </el-sub-menu>
    </el-menu>
  </div>
</template>

<script setup>
import { Platform, UserFilled, Headset, ChatDotSquare, MessageBox, PictureFilled, Setting, Collection } from '@element-plus/icons-vue'
</script>

<style scoped>
.nav-menu-wrapper {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0 24px;
  position: relative;
}

.nav-menu {
  border-right: none;
  background: transparent;
}

.menu-item-content {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.menu-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  color: inherit;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.08);
}

.menu-text {
  font-size: 14px;
  font-weight: 500;
}

:deep(.el-menu-item) {
  height: 48px;
  line-height: 48px;
  margin: 0 12px 4px 12px;
  border-radius: 10px;
  background: transparent !important;
  border: none !important;
  transition: all 0.3s ease;
  font-weight: 500;
}

:deep(.el-menu-item:hover) {
  background: rgba(255, 255, 255, 0.1) !important;
  color: #ffffff !important;
}

:deep(.el-menu-item.is-active) {
  background: linear-gradient(120deg, rgba(124, 58, 237, 0.9), rgba(14, 165, 233, 0.9)) !important;
  color: #ffffff !important;
  box-shadow: 0 8px 20px rgba(14, 165, 233, 0.35);
}

:deep(.el-sub-menu) {
  margin: 0 12px 4px 12px;
}

:deep(.el-sub-menu__title) {
  height: 48px;
  line-height: 48px;
  border-radius: 10px;
  background: transparent !important;
  border: none !important;
  transition: all 0.3s ease;
}

:deep(.el-sub-menu__title:hover) {
  background: rgba(255, 255, 255, 0.1) !important;
  color: #ffffff !important;
}

:deep(.el-sub-menu.is-active .el-sub-menu__title) {
  background: rgba(255, 255, 255, 0.1) !important;
  color: #ffffff !important;
}

:deep(.el-sub-menu__icon-arrow) {
  color: rgba(255, 255, 255, 0.6);
  transition: all 0.3s ease;
}

:deep(.el-sub-menu.is-opened .el-sub-menu__icon-arrow) {
  transform: rotateZ(180deg);
  color: #ffffff;
}

.sub-menu-item {
  height: 40px !important;
  line-height: 40px !important;
  margin: 0 24px 2px 24px !important;
  padding-left: 36px !important;
  border-radius: 8px !important;
  font-size: 13px !important;
  color: rgba(255, 255, 255, 0.75) !important;
  background: transparent !important;
  transition: all 0.3s ease;
}

:deep(.sub-menu-item:hover) {
  background: rgba(255, 255, 255, 0.08) !important;
  color: #ffffff !important;
}

:deep(.sub-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.18) !important;
  color: #ffffff !important;
  font-weight: 600 !important;
}

:deep(.el-menu) {
  border: none;
}

:deep(.el-menu--inline) {
  background: rgba(255, 255, 255, 0.04) !important;
  margin: 6px 0;
  border-radius: 10px;
}

.nav-menu-wrapper::-webkit-scrollbar {
  width: 4px;
}

.nav-menu-wrapper::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.1);
  border-radius: 2px;
}

.nav-menu-wrapper::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.3);
  border-radius: 2px;
}

.nav-menu-wrapper::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.5);
}

.nav-menu-wrapper::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(255, 255, 255, 0.08), transparent 40%);
  pointer-events: none;
}
</style>
