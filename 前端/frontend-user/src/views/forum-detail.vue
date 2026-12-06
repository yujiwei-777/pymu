<template>
  <div class="forum-detail">
    <el-skeleton v-if="loading" :rows="6" animated />
    <el-alert v-else-if="loadError" :title="loadError" type="error" :closable="false" />
    <el-empty v-else-if="!post" description="乐帖不存在" />
    <div v-else class="card" style="padding:16px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
        <h2 style="margin:0;">{{ post.title }}</h2>
        <el-button :type="post.is_liked ? 'success' : 'primary'" :loading="liking" :disabled="!user.isAuthed" @click="toggleLike">
          {{ post.is_liked ? '已点赞' : '点赞' }} · {{ post.like_count }}
        </el-button>
      </div>
      <div class="meta">浏览 {{ post.view_count || 0 }} · 回复 {{ post.reply_count || 0 }} · {{ fmt(post.created_at) }}</div>
      <div class="content">{{ post.content }}</div>
    </div>

    <div v-if="post" class="card" style="padding:16px; margin-top:12px;">
      <h3>互动回复</h3>
      <div v-if="user.isAuthed" class="composer">
        <el-input v-model="draft" type="textarea" :rows="4" :maxlength="10000" placeholder="分享你的想法..." />
        <div style="display:flex;justify-content:flex-end;margin-top:8px;">
          <el-button type="primary" :loading="submitting" :disabled="!draft.trim()" @click="submit">发布回复</el-button>
        </div>
      </div>
      <el-skeleton v-if="loadingReplies" :rows="3" animated />
      <el-alert v-else-if="replyError" :title="replyError" type="error" :closable="false">
        <el-button text @click="loadReplies">重试</el-button>
      </el-alert>
      <el-empty v-else-if="replies.length===0" description="暂无回复" />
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
        <el-pagination v-if="total > perPage" v-model:current-page="page" background layout="prev, pager, next" :total="total" :page-size="perPage" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute } from 'vue-router'
import { getPostDetail, likePost, unlikePost, getPostReplies, replyToPost } from '../api/forum'
import { useUserStore } from '../store/user'

const route = useRoute()
const user = useUserStore()
const id = computed(() => route.params.id)
const post = ref(null)
const loading = ref(true)
const loadError = ref('')
const liking = ref(false)
const replies = ref([])
const page = ref(1)
const perPage = 20
const total = ref(0)
const loadingReplies = ref(false)
const replyError = ref('')
const submitting = ref(false)
const draft = ref('')
let activePost
let activeReplies

watch(id, async (postId, _, onCleanup) => {
  if (!postId) return
  const controller = new AbortController()
  activePost = controller
  onCleanup(() => {
    controller.abort()
    activeReplies?.abort()
  })
  post.value = null
  page.value = 1
  total.value = 0
  replies.value = []
  draft.value = ''
  liking.value = false
  submitting.value = false
  loadError.value = ''
  loading.value = true
  try {
    const { data } = await getPostDetail(postId, { signal: controller.signal })
    if (controller.signal.aborted) return
    post.value = data
    loadReplies()
  } catch (error) {
    if (!controller.signal.aborted && error.response?.status !== 404) {
      loadError.value = '帖子加载失败，请刷新后重试'
    }
  } finally {
    if (!controller.signal.aborted) loading.value = false
  }
}, { immediate: true })

async function loadReplies() {
  if (!post.value) return
  activeReplies?.abort()
  const controller = new AbortController()
  activeReplies = controller
  loadingReplies.value = true
  replyError.value = ''
  try {
    const { data } = await getPostReplies(id.value, { page: page.value, per_page: perPage }, { signal: controller.signal })
    if (controller.signal.aborted) return
    replies.value = data.replies
    total.value = data.total
  } catch {
    if (!controller.signal.aborted) replyError.value = '回复加载失败'
  } finally {
    if (!controller.signal.aborted) loadingReplies.value = false
  }
}

watch(page, loadReplies)

async function toggleLike() {
  if (!post.value || !user.isAuthed || liking.value) return
  const controller = activePost
  const wasLiked = post.value.is_liked
  liking.value = true
  try {
    await (wasLiked ? unlikePost(id.value) : likePost(id.value))
    if (controller.signal.aborted) return
    post.value.is_liked = !wasLiked
    post.value.like_count = Math.max(0, post.value.like_count + (wasLiked ? -1 : 1))
  } catch (error) {
    if (!controller.signal.aborted) ElMessage.error(error.response?.data?.message || '点赞操作失败')
  } finally {
    if (!controller.signal.aborted) liking.value = false
  }
}

async function submit() {
  const content = draft.value.trim()
  if (!content || !post.value || submitting.value) return
  const controller = activePost
  submitting.value = true
  try {
    await replyToPost(id.value, { content })
    if (controller.signal.aborted) return
    draft.value = ''
    post.value.reply_count += 1
    const lastPage = Math.ceil(post.value.reply_count / perPage)
    total.value = Math.max(total.value, post.value.reply_count)
    if (page.value === lastPage) await loadReplies()
    else page.value = lastPage
  } catch (error) {
    if (!controller.signal.aborted) ElMessage.error(error.response?.data?.message || '回复发布失败')
  } finally {
    if (!controller.signal.aborted) submitting.value = false
  }
}

function fmt(t){ return t?.replace('T',' ').split('.')[0] || '' }
</script>

<style scoped>
.meta { color: var(--theme-muted); margin-top: 6px; }
.content { white-space: pre-wrap; margin-top: 12px; line-height: 1.7; }
.reply { padding: 12px 0; border-bottom: 1px solid #eef2f7; }
.reply:last-child{ border: none }
.head { display:flex; gap:10px; align-items:center; color: var(--theme-muted); }
</style>
