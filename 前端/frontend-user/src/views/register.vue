<template>
  <div class="auth-wrap">
    <div class="card auth-card">
      <h2>注册</h2>
      <p class="muted">加入乐迷，享受个性化乐荐</p>
      <el-form :model="form" :rules="rules" ref="formRef" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="3-50个字符" clearable/>
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="邮箱" clearable/>
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="至少6位"/>
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="form.nickname" placeholder="可选"/>
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" placeholder="可选"/>
        </el-form-item>
        <el-button type="primary" size="large" style="width:100%" :loading="loading" @click="onSubmit">注册</el-button>
      </el-form>
      <div style="text-align:center;margin-top:10px;">
        已有账号？<RouterLink to="/login">去登录</RouterLink>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRouter } from 'vue-router'
import { register } from '../api/auth'
import { useUserStore } from '../store/user'

const router = useRouter()
const user = useUserStore()
const formRef = ref()
const form = ref({ username: '', email: '', password: '', nickname: '', phone: '' })
const loading = ref(false)

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '3-50个字符', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '至少6位', trigger: 'blur' }
  ]
}

async function onSubmit() {
  await formRef.value?.validate()
  loading.value = true
  try {
    const { data } = await register(form.value)
    const { access_token, refresh_token, user: info } = data || {}
    user.setTokens(access_token, refresh_token)
    user.setProfile(info)
    router.replace('/')
  } catch (e) {
    ElMessage.error(e?.response?.data?.message || '注册失败')
  } finally { loading.value = false }
}
</script>

<style scoped>
.auth-wrap { display:grid; place-items:center; min-height: calc(100vh - 140px); padding: 32px 0; background: radial-gradient(520px 320px at 22% 16%, rgba(16, 192, 181, 0.12), transparent 60%); }
.auth-card { width: min(520px, 92%); padding: 26px; background: linear-gradient(160deg, rgba(17, 26, 43, 0.94), rgba(12, 19, 33, 0.98)); border: 1px solid rgba(255, 255, 255, 0.06); box-shadow: 0 18px 44px rgba(0, 0, 0, 0.36); }
.muted { color: var(--theme-muted); margin-top: -4px; margin-bottom: 12px; }
</style>
