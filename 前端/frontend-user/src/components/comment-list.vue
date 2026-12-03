<template>
  <div class="card" style="padding:16px;">
    <h3 style="margin:0 0 12px;">乐评</h3>
    <div v-if="authed" class="composer">
      <el-input v-model="content" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="分享你的听后感受..." />
      <div style="display:flex;justify-content:flex-end;margin-top:8px;">
        <el-button type="primary" :loading="submitting" @click="submit">发表评论</el-button>
      </div>
    </div>
    <el-empty v-if="list.length === 0" description="暂无评论" />
    <div v-else class="items">
      <div class="comment" v-for="c in list" :key="c.id">
        <div class="header">
          <strong>{{ c.user?.nickname || c.user?.username || '用户' }}</strong>
          <span class="time">{{ fmt(c.created_at) }}</span>
        </div>
        <div class="body">{{ c.content }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch, computed } from 'vue'
import { getComments, addComment } from '../api/items'
import { useUserStore } from '../store/user'

const props = defineProps({ itemId: { type: [String, Number], required: true } })
const user = useUserStore()
const authed = computed(() => user.isAuthed)
const list = ref([])
const content = ref('')
const submitting = ref(false)

async function load() {
  try {
    const { data } = await getComments(props.itemId, { page: 1, per_page: 50 })
    list.value = data?.items || []
  } catch {}
}
async function submit() {
  if (!content.value.trim()) return
  submitting.value = true
  try {
    await addComment(props.itemId, { content: content.value.trim() })
    content.value = ''
    load()
  } finally { submitting.value = false }
}
onMounted(load)
watch(() => props.itemId, load)

function fmt(t) { return t?.replace('T', ' ').split('.')[0] || '' }
</script>

<style scoped>
.comment { padding: 12px 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05); }
.comment:last-child { border: none; }
.header { display: flex; gap: 8px; align-items: center; color: var(--theme-muted); }
.body { margin-top: 6px; font-size: 14px; line-height: 1.6; color: var(--theme-text); }
.composer { margin-bottom: 16px; }
</style>
