<template>
  <div class="card" v-loading="loading">
    <div class="page-header">
      <el-page-header content="用户详情" @back="$router.back()" />
      <div class="page-actions">
        <el-button type="primary" @click="$router.push(`/app/users/${id}/edit`)">编辑</el-button>
      </div>
    </div>
    <el-descriptions :column="2" border>
      <el-descriptions-item label="ID">{{ data.id }}</el-descriptions-item>
      <el-descriptions-item label="用户名">{{ data.username }}</el-descriptions-item>
      <el-descriptions-item label="邮箱">{{ data.email }}</el-descriptions-item>
      <el-descriptions-item label="手机号">{{ data.phone }}</el-descriptions-item>
      <el-descriptions-item label="昵称">{{ data.nickname }}</el-descriptions-item>
      <el-descriptions-item label="角色">{{ data.role }}</el-descriptions-item>
      <el-descriptions-item label="状态">
        <el-tag :type="data.status === 1 ? 'success' : 'info'">{{ data.status === 1 ? '正常' : '禁用' }}</el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="头像">
        <el-avatar :size="48" :src="img(data.avatar)" />
      </el-descriptions-item>
    </el-descriptions>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { usersApi } from '@/api/modules/users'
import { resolveFileUrl } from '@/utils/file'

const route = useRoute()
const id = route.params.id
const data = ref({})
const loading = ref(false)
const img = (v) => resolveFileUrl(v)

async function fetchDetail() {
  loading.value = true
  try {
    const { data: d } = await usersApi.get(id)
    data.value = d
  } finally { loading.value = false }
}

onMounted(fetchDetail)
</script>

