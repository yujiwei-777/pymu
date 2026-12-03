<template>
  <div class="card">
    <div class="page-header">
      <el-page-header :content="isEdit ? '编辑音乐' : '新增音乐'" @back="$router.back()" />
    </div>
    <el-form :model="form" label-width="100px" ref="formRef">
      <el-row :gutter="12">
        <el-col :span="12"><el-form-item label="名称" prop="name" :rules="[{ required: true, message: '请输入名称' }]"><el-input v-model="form.name" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="分类"><el-select v-model="form.category_id" style="width:100%"><el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" /></el-select></el-form-item></el-col>
        <el-col :span="24"><el-form-item label="简介"><el-input type="textarea" v-model="form.summary" :rows="3" /></el-form-item></el-col>
        <el-col :span="24">
          <el-form-item label="详情">
            <div class="wang-editor-container">
              <Toolbar :editor="editorRef" :defaultConfig="toolbarConfig" class="wang-editor-toolbar" />
              <Editor v-model="form.detail" :defaultConfig="editorConfig" @onCreated="handleCreated" class="wang-editor-content" />
            </div>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="封面图片">
            <el-upload
              :action="uploadUrl"
              :headers="uploadHeaders"
              :show-file-list="false"
              :on-success="(res)=>{ form.cover_image = res.url }"
            >
              <el-button>上传封面</el-button>
            </el-upload>
            <div v-if="form.cover_image" style="margin-top:8px">
              <el-image :src="img(form.cover_image)" style="width:120px;height:120px" fit="cover" />
            </div>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="附件">
            <el-upload :action="uploadUrl" :headers="uploadHeaders" :show-file-list="false" :on-success="(res)=>{ form.file_path = res.url }">
              <el-button>上传附件</el-button>
            </el-upload>
            <div v-if="form.file_path" style="margin-top:8px; color:#909399">{{ form.file_path }}</div>
          </el-form-item>
        </el-col>
        <!-- Price field hidden but still included in API calls -->
        <!-- <el-col :span="8"><el-form-item label="价格"><el-input-number v-model="form.price" :min="0" :precision="2" :step="1" style="width:100%" /></el-form-item></el-col> -->
        <el-col :span="8"><el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item></el-col>
      </el-row>
      <div style="margin-top:8px">
        <el-button type="primary" :loading="submitting" @click="onSubmit">保存</el-button>
        <el-button @click="$router.back()">返回</el-button>
      </div>
    </el-form>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, onBeforeUnmount, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { itemsApi } from '@/api/modules/items'
import { categoriesApi } from '@/api/modules/categories'
import { ElMessage } from 'element-plus'
import { resolveFileUrl } from '@/utils/file'
import { Editor, Toolbar } from '@wangeditor/editor-for-vue'
import '@wangeditor/editor/dist/css/style.css'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const id = computed(() => route.params.id)
const isEdit = computed(() => Boolean(id.value))
const formRef = ref()
const submitting = ref(false)
const form = ref({ name: '', category_id: null, summary: '', detail: '<p></p>', cover_image: '', file_path: '', price: null, status: 1 })
const categories = ref([])
const img = (v) => resolveFileUrl(v)

const editorRef = shallowRef(null)
const toolbarConfig = {}
const editorConfig = { placeholder: '请输入内容...' }
const handleCreated = (editor) => { editorRef.value = editor }
onBeforeUnmount(() => { const editor = editorRef.value; if (editor) editor.destroy() })

const uploadUrl = `${(import.meta.env.VITE_FILE_BASE || '').replace(/\/$/, '')}/api/admin/upload`
const uploadHeaders = { Authorization: `Bearer ${auth.token}` }

// 配置富文本编辑器图片上传（严格对接 /api/admin/upload）
editorConfig.MENU_CONF = editorConfig.MENU_CONF || {}
editorConfig.MENU_CONF['uploadImage'] = {
  server: uploadUrl,
  fieldName: 'file',
  headers: uploadHeaders,
  // 默认 2MB，调大避免常见图片被拦截
  maxFileSize: 10 * 1024 * 1024, // 10MB
  // 进度与错误反馈
  onProgress(progress) { /* 可视化进度可按需扩展 */ },
  onSuccess(file, res) { /* 成功回调保留以便排查 */ },
  onFailed(file, res) {
    console.error('WangEditor upload failed:', file?.name, res)
    ElMessage.error(res?.message || '图片上传失败')
  },
  onError(file, err, res) {
    console.error('WangEditor upload error:', file?.name, err, res)
    if (String(err)?.includes('exceeds maximum allowed size')) {
      ElMessage.error('图片过大，请选择不超过 10MB 的图片')
    } else {
      ElMessage.error('图片上传出错，请稍后重试')
    }
  },
  // 超时时间、文件类型等可按需拓展
  // 自定义插入，适配后端 UploadResponse { message, filename, url }
  customInsert(res, insertFn) {
    try {
      const rawUrl = res?.url || res?.data?.url
      if (!rawUrl) return
      const fullUrl = resolveFileUrl(rawUrl)
      insertFn(fullUrl, res?.filename || '', fullUrl)
    } catch (e) {
      // 忽略插入异常，避免影响编辑
      console.error('WangEditor customInsert error:', e)
    }
  },
}

async function loadDetail() {
  if (!isEdit.value) return
  try {
    const response = await itemsApi.get(id.value)
    // 兼容不同后端响应结构：data | { data } | { item }
    const payload = response?.data ?? response
    const data = payload?.data ?? payload?.item ?? payload

    // 保持同一个表单引用，避免重置编辑器与校验状态
    Object.assign(form.value, data || {})
    form.value.price = data?.price ?? 0
    form.value.detail = data?.detail ?? '<p></p>'
  } catch (error) {
    console.error('Load Detail Error:', error)
  }
}

async function loadCategories() {
  const { data } = await categoriesApi.list({ page: 1, per_page: 100 })
  categories.value = Array.isArray(data) ? data : (data?.items || data?.categories || [])
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      if (isEdit.value) {
        const payload = { ...form.value }; delete payload.id
        await itemsApi.update(id.value, payload)
        ElMessage.success('更新成功')
      } else {
        await itemsApi.create(form.value)
        ElMessage.success('创建成功')
      }
      router.push('/app/items')
    } finally { submitting.value = false }
  })
}

onMounted(() => { loadCategories(); loadDetail() })
</script>

<style scoped>
.wang-editor-container {
  width: 100%;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
}

.wang-editor-toolbar {
  border: none !important;
  border-bottom: 1px solid #dcdfe6 !important;
}

.wang-editor-content {
  border: none !important;
  min-height: 300px;
  width: 100%;
}

/* 确保编辑器内容区域正确显示 */
:deep(.w-e-text-container) {
  min-height: 300px !important;
}

/* 修复编辑器与下方元素的间距 */
.wang-editor-container + * {
  margin-top: 16px;
}
</style>
