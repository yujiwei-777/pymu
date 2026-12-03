<template>
  <div class="forum-detail">
    <el-skeleton v-if="loading" :rows="6" animated />
    <el-empty v-else-if="!post" description="乐帖不存在" />
    <div v-else class="card" style="padding:16px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <h2 style="margin:0;">{{ post.title }}</h2>
        <el-button :type="liked ? 'success':'primary'" @click="toggleLike">{{ liked ? '已点赞':'点赞' }}</el-button>
      </div>
      <div class="meta">浏览 {{ post.view_count || 0 }} · 回复 {{ post.reply_count || 0 }} · {{ fmt(post.created_at) }}</div>
      <div class="content">{{ post.content }}</div>
    </div>

    <div class="card" style="padding:16px; margin-top:12px;">
      <h3>互动回复</h3>
      <div v-if="user.isAuthed" class="composer">
        <el-input v-model="reply.content" type="textarea" :rows="4" placeholder="分享你的想法..." />
        <div style="display:flex;justify-content:flex-end;margin-top:8px;">
          <el-button type="primary" :loading="submitting" @click="submit">发布回复</el-button>
        </div>
      </div>
      <el-empty v-if="replies.length===0" description="暂无回复" />
      <div v-else class="replies">
        <div v-for="r in replies" :key="r.id" class="reply">
          <div class="head">
            <strong>{{ r.user?.nickname || r.user?.username || '用户' }}</strong>
            <span class="time">{{ fmt(r.created_at) }}</span>
          </div>
          <div class="body">{{ r.content }}</div>
        </div>
      </div>
      <div style="display:flex;justify-content:center;margin-top:8px;">
        <el-pagination background layout="prev, pager, next" :total="total" :page-size="per_page" :current-page="page" @current-change="(p)=>{page=p; loadReplies()}" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getPostDetail, likePost, unlikePost, getPostReplies, replyToPost } from '../api/forum'
import { useUserStore } from '../store/user'

const route = useRoute()
const user = useUserStore()
const id = route.params.id
const post = ref(null)
const loading = ref(true)
const liked = ref(false)

async function load() {
  loading.value = true
  try { const { data } = await getPostDetail(id); post.value = data; liked.value = !!data?.is_liked } finally { loading.value = false }
}

async function toggleLike() {
  if (liked.value) { await unlikePost(id); liked.value = false }
  else { await likePost(id); liked.value = true }
}

const replies = ref([])
const page = ref(1)
const per_page = ref(20)
const total = ref(0)
async function loadReplies() {
  const { data } = await getPostReplies(id, { page: page.value, per_page: per_page.value })
  replies.value = data?.replies || []
  total.value = data?.total || 0
}

const submitting = ref(false)
const reply = ref({ content: '' })
async function submit() { if(!reply.value.content?.trim()) return; submitting.value=true; try{ await replyToPost(id, { content: reply.value.content.trim() }); reply.value.content=''; loadReplies() } finally { submitting.value=false } }

onMounted(() => { load(); loadReplies() })

function fmt(t){ return t?.replace('T',' ').split('.')[0] || '' }
</script>

<style scoped>
.meta { color: var(--theme-muted); margin-top: 6px; }
.content { white-space: pre-wrap; margin-top: 12px; line-height: 1.7; }
.reply { padding: 12px 0; border-bottom: 1px solid #eef2f7; }
.reply:last-child{ border: none }
.head { display:flex; gap:10px; align-items:center; color: var(--theme-muted); }
</style>
