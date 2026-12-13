<template>
  <!-- 全局播放器 -->
  <div class="app-root">
    <NavBar />
    <main class="main">
      <div class="container">
        <transition name="page" mode="out-in">
          <RouterView />
        </transition>
      </div>
    </main>
    <PlayerBar />
  
    
    <footer class="site-footer">
      <div class="container" style="padding:16px;display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <div style="display:flex;align-items:center;gap:8px;color:var(--theme-muted);">
          <span>音乐推荐系统</span>
        </div>
        <div style="display:flex;gap:12px;">
          <RouterLink to="/">首页</RouterLink>
          <RouterLink to="/items">音乐库</RouterLink>
          <RouterLink to="/recommend">为你推荐</RouterLink>
          <RouterLink to="/forum">音乐社区</RouterLink>
          <RouterLink to="/about">关于本站</RouterLink>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { RouterView, RouterLink } from 'vue-router'
import NavBar from './components/nav-bar.vue'
// 引入播放器组件
import PlayerBar from './components/PlayerBar.vue'
</script>

<style scoped>
/* 调整主内容区底部内边距，避免被播放器遮挡（原36px改为100px） */
.main { padding: 18px 0 100px; }
.app-root { min-height: 100vh; display: grid; grid-template-columns:minmax(0,1fr); grid-template-rows: auto 1fr auto; }
.site-footer {padding-bottom:100px}
.site-footer .container {box-sizing:border-box}
.site-footer .container,.site-footer .container > div {flex-wrap:wrap}
a { color: var(--theme-primary); text-decoration: none; }
a:hover { color: var(--theme-primary-600); }
</style>
