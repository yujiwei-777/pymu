<template>
  <div>
    <div class="card" v-loading="loading">
      <div class="page-header">
        <el-page-header content="帖子详情" @back="$router.back()" />
        <div class="page-actions">
          <el-button type="primary" @click="updateStatus(1)">正常</el-button>
          <el-button type="warning" @click="updateStatus(0)">隐藏</el-button>
          <el-popconfirm title="确认删除该帖子？" @confirm="remove()"><template #reference><el-button type="danger">删除</el-button></template></el-popconfirm>
        </div>
      </div>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="ID">{{ post.id }}</el-descriptions-item>
        <el-descriptions-item label="标题" :span="2">{{ post.title }}</el-descriptions-item>
        <el-descriptions-item label="分类">{{ post.category }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="post.status === 1 ? 'success' : 'info'">{{ post.status === 1 ? '正常' : '隐藏' }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="内容" :span="2">{{ post.content }}</el-descriptions-item>
      </el-descriptions>
    </div>
    <div class="card" style="margin-top:12px">
      <div style="font-weight:600;margin-bottom:8px">回复列表</div>
      <el-table :data="replies" :loading="loadingReplies">
        <el-table-column type="index" width="60" />
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="content" label="内容" min-width="240" />
        <el-table-column prop="like_count" label="点赞" width="100" />
        <el-table-column prop="created_at" label="时间" width="180" />
      </el-table>
      <div style="margin-top:10px;text-align:right">
        <el-pagination background layout="prev, pager, next" :page-size="query.per_page" :current-page="query.page" @current-change="(p)=>{query.page=p; loadReplies()}" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { forumApi } from '@/api/modules/forum'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const id = route.params.id
const post = ref({})
const loading = ref(false)
const replies = ref([])
const loadingReplies = ref(false)
const query = reactive({ page: 1, per_page: 10 })

async function loadDetail() { loading.value = true; try { const { data } = await forumApi.postDetail(id); post.value = data } finally { loading.value = false } }
async function loadReplies() { loadingReplies.value = true; try { const { data } = await forumApi.replies(id, query); replies.value = data?.replies || data || [] } finally { loadingReplies.value = false } }
async function updateStatus(status) { await forumApi.updatePost(id, { ...post.value, status }); ElMessage.success('已更新状态'); loadDetail() }
async function remove() { await forumApi.removePost(id); ElMessage.success('删除成功'); router.back() }

onMounted(() => { loadDetail(); loadReplies() })
</script>

