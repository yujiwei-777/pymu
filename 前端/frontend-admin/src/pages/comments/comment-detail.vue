<template>
  <div class="card" v-loading="loading">
    <div class="page-header">
      <el-page-header content="评论详情" @back="$router.back()" />
    </div>
    <el-descriptions :column="2" border>
      <el-descriptions-item label="ID">{{ data.id }}</el-descriptions-item>
      <el-descriptions-item label="用户ID">{{ data.user_id }}</el-descriptions-item>
      <el-descriptions-item label="音乐ID">{{ data.item_id }}</el-descriptions-item>
      <el-descriptions-item label="评分">{{ data.rating }}</el-descriptions-item>
      <el-descriptions-item label="状态">
        <el-tag :type="data.status === 1 ? 'success' : 'info'">{{ data.status === 1 ? '通过' : '隐藏' }}</el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="时间">{{ data.created_at }}</el-descriptions-item>
      <el-descriptions-item label="内容" :span="2">{{ data.content }}</el-descriptions-item>
    </el-descriptions>
    <div style="margin-top:10px">
      <el-button type="primary" @click="updateStatus(1)">通过</el-button>
      <el-button type="warning" @click="updateStatus(0)">隐藏</el-button>
      <el-popconfirm title="确认删除该评论？" @confirm="remove()"><template #reference><el-button type="danger">删除</el-button></template></el-popconfirm>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { commentsApi } from '@/api/modules/comments'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const id = route.params.id
const data = ref({})
const loading = ref(false)

async function fetchDetail() { loading.value = true; try { const { data: d } = await commentsApi.get(id); data.value = d } finally { loading.value = false } }
async function updateStatus(status) { await commentsApi.update(id, { ...data.value, status }); ElMessage.success('已更新状态'); fetchDetail() }
async function remove() { await commentsApi.remove(id); ElMessage.success('删除成功'); router.back() }

onMounted(fetchDetail)
</script>
