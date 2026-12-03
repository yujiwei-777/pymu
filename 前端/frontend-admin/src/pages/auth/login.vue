<template>
  <div class="login-page">
    <div class="sound-wave"></div>
    <div class="login-container">
      <div class="login-hero">
        <div class="hero-content">
          <el-tag size="large" effect="dark" class="hero-badge">Music Intelligence</el-tag>
          <h1>音乐推荐系统管理端</h1>
          <p>构建你的专属音乐宇宙，洞察用户喜好、谱写智能推荐策略。</p>
          <ul class="hero-list">
            <li>实时曲库数据监控</li>
            <li>智能乐评审核</li>
            <li>高效内容运营</li>
          </ul>
        </div>
        <div class="hero-visual">
          <div class="vinyl">
            <div class="vinyl-center"></div>
          </div>
          <div class="equalizer">
            <span v-for="i in 12" :key="i"></span>
          </div>
        </div>
      </div>
      
      <div class="login-card">
        <el-form 
          :model="form" 
          ref="formRef" 
          class="login-form"
          @keyup.enter="onSubmit"
        >
          <el-form-item 
            prop="username" 
            :rules="[{ required: true, message: '请输入用户名或邮箱' }]"
          >
            <el-input 
              v-model="form.username" 
              placeholder="用户名或邮箱" 
              size="large"
              clearable
              class="form-input"
            >
              <template #prefix>
                <el-icon><User /></el-icon>
              </template>
            </el-input>
          </el-form-item>
          
          <el-form-item 
            prop="password" 
            :rules="[{ required: true, message: '请输入密码' }]"
          >
            <el-input 
              v-model="form.password" 
              :type="showPwd ? 'text' : 'password'" 
              placeholder="请输入密码" 
              size="large"
              clearable
              class="form-input"
            >
              <template #prefix>
                <el-icon><Lock /></el-icon>
              </template>
              <template #suffix>
                <el-icon @click="showPwd = !showPwd" class="password-toggle">
                  <View v-if="showPwd" />
                  <Hide v-else />
                </el-icon>
              </template>
            </el-input>
          </el-form-item>
          
          <div class="form-actions">
            <el-button 
              type="primary" 
              :loading="loading" 
              @click="onSubmit" 
              size="large"
              class="login-button"
            >
              <span v-if="!loading">进入控制台</span>
              <span v-else>登录中...</span>
            </el-button>
          </div>
        </el-form>
      </div>
      
      <div class="login-footer">
        <p class="copyright">© 音乐推荐系统管理平台 All Rights Reserved</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { ElMessage } from 'element-plus'
import { User, Lock, View, Hide } from '@element-plus/icons-vue'

const formRef = ref()
const form = ref({ username: '', password: '' })
const loading = ref(false)
const showPwd = ref(false)
const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const onSubmit = async () => {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    loading.value = true
    try {
      await auth.login(form.value)
      ElMessage.success('登录成功')
      const redirect = route.query.redirect || '/app/dashboard'
      router.replace(String(redirect))
    } catch (e) {
      ElMessage.error(e?.response?.data?.message || '登录失败，请检查用户名和密码')
    } finally {
      loading.value = false
    }
  })
}
</script>

<style scoped>
.login-page {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 20% 20%, rgba(79, 70, 229, 0.6), rgba(124, 58, 237, 0.4)),
    linear-gradient(120deg, #0f172a, #1a1034);
  position: relative;
  overflow: hidden;
  padding: 40px 20px;
}

.sound-wave {
  position: absolute;
  top: -20%;
  left: 50%;
  width: 120%;
  height: 120%;
  background: radial-gradient(circle, rgba(14, 165, 233, 0.15), transparent 60%);
  transform: translateX(-50%);
  filter: blur(60px);
}

.login-container {
  position: relative;
  z-index: 10;
  width: 1080px;
  max-width: 100%;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 40px;
  align-items: center;
  animation: fadeInUp 0.8s ease-out;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(30px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.login-card {
  padding: 48px;
  background: rgba(6, 6, 18, 0.82);
  backdrop-filter: blur(24px);
  border-radius: 24px;
  box-shadow: 0 30px 60px rgba(0, 0, 0, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.12);
}

.login-form {
  margin-top: 10px;
}

.form-input {
  margin-bottom: 24px;
}

:deep(.el-input__wrapper) {
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.06);
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.2) inset;
  transition: all 0.3s ease;
  color: #fff;
}

:deep(.el-input__inner) {
  color: #fff;
}

:deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px rgba(14, 165, 233, 0.6) inset;
}

:deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 2px rgba(14, 165, 233, 0.8) inset;
}

:deep(.el-input__prefix) {
  color: #909399;
}

.password-toggle {
  cursor: pointer;
  color: #909399;
  transition: color 0.3s ease;
}

.password-toggle:hover {
  color: #409eff;
}

.form-actions {
  margin-top: 32px;
}

.login-button {
  width: 100%;
  height: 48px;
  border-radius: 16px;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(135deg, #7c3aed 0%, #0ea5e9 100%);
  border: none;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
  box-shadow: 0 20px 40px rgba(15, 118, 230, 0.35);
}

.login-button::before {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
  transition: left 0.5s ease;
}

.login-button:hover::before {
  left: 100%;
}

.login-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(64, 158, 255, 0.3);
}

.login-button:active {
  transform: translateY(0);
}

.login-footer {
  grid-column: span 2;
  text-align: right;
  margin-top: 8px;
}

.copyright {
  margin: 0;
  font-size: 14px;
  color: rgba(255, 255, 255, 0.7);
}

.login-hero {
  color: #fff;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.hero-content h1 {
  margin: 12px 0;
  font-size: 38px;
  font-weight: 700;
  line-height: 1.2;
}

.hero-content p {
  margin: 0;
  font-size: 16px;
  color: rgba(255, 255, 255, 0.8);
}

.hero-list {
  margin: 24px 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.hero-list li {
  padding: 10px 16px;
  background: rgba(255, 255, 255, 0.08);
  border-radius: 999px;
  font-size: 14px;
}

.hero-badge {
  border-radius: 999px;
  border: none;
  background: rgba(14, 165, 233, 0.2);
  backdrop-filter: blur(6px);
}

.hero-visual {
  position: relative;
  display: flex;
  align-items: flex-end;
  gap: 16px;
}

.vinyl {
  width: 180px;
  height: 180px;
  border-radius: 50%;
  border: 10px solid rgba(255, 255, 255, 0.08);
  background: conic-gradient(from 45deg, rgba(124, 58, 237, 0.5), rgba(14, 165, 233, 0.5), rgba(244, 114, 182, 0.5));
  position: relative;
  animation: spin 8s linear infinite;
}

.vinyl-center {
  position: absolute;
  inset: 50%;
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: #0f172a;
  transform: translate(-50%, -50%);
  box-shadow: inset 0 0 0 6px rgba(255, 255, 255, 0.1);
}

.equalizer {
  display: flex;
  align-items: flex-end;
  gap: 6px;
  height: 160px;
}

.equalizer span {
  width: 6px;
  border-radius: 999px;
  background: linear-gradient(180deg, rgba(14, 165, 233, 0.9), rgba(124, 58, 237, 0.9));
  animation: equalize 1.4s infinite;
  animation-delay: calc(var(--i, 1) * 0.08s);
}

.equalizer span:nth-child(n) {
  --i: 1;
}

.equalizer span:nth-child(odd) { animation-duration: 1s; }
.equalizer span:nth-child(3n) { animation-duration: 1.6s; }

@keyframes equalize {
  0% { height: 20%; opacity: 0.8; }
  50% { height: 100%; opacity: 1; }
  100% { height: 30%; opacity: 0.9; }
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (max-width: 768px) {
  .login-container {
    grid-template-columns: 1fr;
    width: 100%;
  }
  
  .login-hero {
    text-align: center;
  }
  
  .hero-list {
    justify-content: center;
  }
  
  .login-footer {
    grid-column: 1;
    text-align: center;
  }
}
</style>
