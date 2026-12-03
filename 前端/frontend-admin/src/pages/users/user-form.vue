<template>
  <div class="card">
    <div class="page-header">
      <el-page-header :content="isEdit ? '编辑用户' : '新增用户'" @back="$router.back()" />
    </div>
    <el-form :model="form" label-width="100px" ref="formRef">
      <el-row :gutter="12">
        <el-col :span="12">
          <el-form-item label="用户名" prop="username" :rules="[{ required: true, message: '请输入用户名' }]"><el-input v-model="form.username" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="邮箱" prop="email" :rules="[{ required: true, message: '请输入邮箱' }]"><el-input v-model="form.email" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item v-if="!isEdit" label="密码" prop="password" :rules="[{ required: true, message: '请输入密码' }]"><el-input v-model="form.password" type="password" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="手机号"><el-input v-model="form.phone" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="昵称"><el-input v-model="form.nickname" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="角色"><el-select v-model="form.role" style="width:100%"><el-option label="admin" value="admin" /><el-option label="user" value="user" /></el-select></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item>
        </el-col>
      </el-row>
      <div style="margin-top:8px">
        <el-button type="primary" :loading="submitting" @click="onSubmit">保存</el-button>
        <el-button @click="$router.back()">返回</el-button>
      </div>
    </el-form>
  </div>
  
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { usersApi } from '@/api/modules/users'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const isEdit = computed(() => Boolean(id.value))
const formRef = ref()
const submitting = ref(false)
const form = ref({ username: '', email: '', phone: '', nickname: '', role: 'user', status: 1, password: '' })

async function loadDetail() {
  if (!isEdit.value) return
  const { data } = await usersApi.get(id.value)
  form.value = { ...form.value, ...data }
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      if (isEdit.value) {
        const payload = { ...form.value }
        delete payload.id
        if (!payload.password) delete payload.password
        await usersApi.update(id.value, payload)
        ElMessage.success('更新成功')
      } else {
        await usersApi.create(form.value)
        ElMessage.success('创建成功')
      }
      router.push('/app/users')
    } finally {
      submitting.value = false
    }
  })
}

onMounted(loadDetail)
</script>

