<template>
  <div class="auth-wrap">
    <div class="card auth-card">
      <h2>登录</h2>
      <p class="muted">欢迎回到音浪，开启你的聆听之旅</p>
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item label="用户名或邮箱" prop="username">
          <el-input v-model="form.username" placeholder="用户名或邮箱" clearable />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" :type="showPwd ? 'text':'password'" placeholder="密码" show-password/>
        </el-form-item>
        <div class="row">
          <el-checkbox v-model="remember">记住登录</el-checkbox>
          <RouterLink to="/register">没有账号？注册</RouterLink>
        </div>
        <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="onSubmit">登录</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import { login } from '../api/auth'
import { useUserStore } from '../store/user'

const router = useRouter()
const route = useRoute()
const user = useUserStore()

const formRef = ref()
const form = ref({ username: '', password: '' })
const remember = ref(true)
const showPwd = ref(false)
const loading = ref(false)

const rules = {
  username: [{ required: true, message: '请输入用户名/邮箱', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

async function onSubmit() {
  await formRef.value?.validate()
  loading.value = true
  try {
    const { data } = await login(form.value)
    const { access_token, refresh_token, user: info } = data || {}
    user.setTokens(access_token, refresh_token)
    user.setProfile(info)
    const redirect = route.query.redirect || '/'
    router.replace(String(redirect))
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-wrap { display:grid; place-items:center; min-height: calc(100vh - 140px); padding: 32px 0; background: radial-gradient(520px 320px at 22% 16%, rgba(16, 192, 181, 0.12), transparent 60%); }
.auth-card { width: min(520px, 92%); padding: 26px; background: linear-gradient(160deg, rgba(17, 26, 43, 0.94), rgba(12, 19, 33, 0.98)); border: 1px solid rgba(255, 255, 255, 0.06); box-shadow: 0 18px 44px rgba(0, 0, 0, 0.36); }
.muted { color: var(--theme-muted); margin-top: -4px; margin-bottom: 12px; }
.row { display:flex; align-items:center; justify-content:space-between; margin: 4px 0 16px; }
</style>
