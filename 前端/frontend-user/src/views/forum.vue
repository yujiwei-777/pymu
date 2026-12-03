<template>
  <div class="forum-page">
    <div class="card" style="padding:12px; margin-bottom:12px; display:flex; align-items:center; justify-content:space-between; gap: 12px; flex-wrap: wrap;">
      <div style="display:flex; align-items:center; gap:10px;">
        <span>排序:</span>
        <el-radio-group v-model="sort" @change="reload">
          <el-radio-button label="latest">最新</el-radio-button>
          <el-radio-button label="hot">热门</el-radio-button>
          <el-radio-button label="replies">回复数</el-radio-button>
        </el-radio-group>
      </div>
      <div>
        <el-button type="primary" :disabled="!user.isAuthed" @click="creating = true">发布乐帖</el-button>
      </div>
    </div>

    <el-empty v-if="list.length === 0" description="暂无帖子" />
    <div v-else class="posts">
      <div class="post card" v-for="p in list" :key="p.id" @click="$router.push(`/forum/${p.id}`)">
        <div class="title">{{ p.title }}</div>
        <div class="excerpt">{{ p.content?.slice(0, 120) }}</div>
        <div class="meta">
          <span>回复 {{ p.reply_count || 0 }}</span>
          <span>浏览 {{ p.view_count || 0 }}</span>
          <span>{{ fmt(p.created_at) }}</span>
        </div>
      </div>
    </div>

    <div style="display:flex; justify-content:center; margin: 14px 0;">
      <el-pagination background layout="prev, pager, next" :page-size="per_page" :total="total" :current-page="page" @current-change="(p)=>{page=p; reload()}" />
    </div>

    <el-dialog v-model="creating" title="发布讨论（音乐社区）" width="640px">
      <el-form :model="post">
        <el-form-item label="标题"><el-input v-model="post.title" maxlength="200" show-word-limit /></el-form-item>
        <el-form-item label="内容"><el-input type="textarea" :rows="8" v-model="post.content" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="creating=false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="submitPost">发布</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { getPosts, createPost } from '../api/forum'
import { useUserStore } from '../store/user'

const user = useUserStore()
const list = ref([])
const sort = ref('latest')
const page = ref(1)
const per_page = ref(20)
const total = ref(0)

async function reload() {
  const { data } = await getPosts({ page: page.value, per_page: per_page.value, sort: sort.value })
  list.value = data?.posts || []
  total.value = data?.total || 0
}
onMounted(reload)

const creating = ref(false)
const submitting = ref(false)
const post = ref({ title: '', content: '' })
async function submitPost() {
  if (!post.value.title?.trim() || !post.value.content?.trim()) return
  submitting.value = true
  try { await createPost({ title: post.value.title.trim(), content: post.value.content.trim() }); creating.value = false; post.value = { title: '', content: '' }; reload() } finally { submitting.value = false }
}

function fmt(t) { return t?.replace('T', ' ').split('.')[0] || '' }
</script>

<style scoped>
.posts { display: grid; gap: 12px; }
.post { padding: 14px; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease; border: 1px solid rgba(255, 255, 255, 0.04); }
.post:hover { transform: translateY(-4px); box-shadow: 0 20px 36px rgba(0,0,0,0.3); border-color: rgba(16, 192, 181, 0.24); }
.title { font-weight: 800; font-size: 18px; letter-spacing: 0.2px; }
.excerpt { color: var(--theme-muted); margin-top: 6px; line-height: 1.6; }
.meta { margin-top: 10px; display:flex; gap:14px; color: var(--theme-muted); font-size: 12px; flex-wrap: wrap; }
</style>
