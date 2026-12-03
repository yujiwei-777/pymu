<template>
  <div class="app-shell">
    <div class="app-gradient app-gradient-1"></div>
    <div class="app-gradient app-gradient-2"></div>
    <div class="app-noise"></div>
    <div class="app-content">
      <router-view />
      <el-backtop :right="24" :bottom="24" />
      <el-config-provider namespace="el">
      </el-config-provider>
    </div>
  </div>
</template>

<script setup>
</script>

<style scoped>
.app-shell {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
}

.app-gradient {
  position: fixed;
  filter: blur(80px);
  opacity: 0.6;
  z-index: 0;
}

.app-gradient-1 {
  top: -120px;
  left: -80px;
  width: 420px;
  height: 420px;
  background: radial-gradient(circle, rgba(124, 58, 237, 0.5), transparent 60%);
}

.app-gradient-2 {
  bottom: -160px;
  right: -80px;
  width: 480px;
  height: 480px;
  background: radial-gradient(circle, rgba(14, 165, 233, 0.45), transparent 60%);
}

.app-noise {
  position: fixed;
  inset: 0;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160' viewBox='0 0 160 160'%3E%3Crect width='1' height='1' fill='rgba(255,255,255,0.12)'/%3E%3C/svg%3E");
  opacity: 0.2;
  pointer-events: none;
  z-index: 0;
}

.app-content {
  position: relative;
  z-index: 1;
}

:deep(.el-backtop) {
  background: linear-gradient(135deg, #7c3aed, #0ea5e9);
  border: none;
  box-shadow: 0 14px 25px rgba(15, 118, 230, 0.35);
}
</style>
