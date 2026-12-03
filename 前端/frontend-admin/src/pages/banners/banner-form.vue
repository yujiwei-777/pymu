<template>
  <div class="card">
    <div class="page-header">
      <el-page-header :content="isEdit ? '编辑轮播图' : '新增轮播图'" @back="$router.back()" />
    </div>
    <el-form :model="form" label-width="100px" ref="formRef">
      <el-row :gutter="12">
        <el-col :span="12"><el-form-item label="标题" prop="title" :rules="[{ required: true, message: '请输入标题' }]"><el-input v-model="form.title" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="链接"><el-input v-model="form.link_url" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item></el-col>
        <el-col :span="24">
          <el-form-item label="图片">
            <el-upload :action="uploadUrl" :headers="uploadHeaders" :show-file-list="false" :on-success="(res)=>{ form.image_path = res.url }">
              <el-button>上传图片</el-button>
            </el-upload>
            <div v-if="form.image_path" style="margin-top:8px">
              <el-image :src="img(form.image_path)" style="width:200px;height:120px" fit="cover" />
            </div>
          </el-form-item>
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
import { bannersApi } from '@/api/modules/banners'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { resolveFileUrl } from '@/utils/file'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const isEdit = computed(() => Boolean(id.value))
const formRef = ref()
const submitting = ref(false)
const form = ref({ title: '', image_path: '', link_url: '', sort_order: 0, status: 1 })
const img = (v) => resolveFileUrl(v)

const uploadUrl = `${(import.meta.env.VITE_FILE_BASE || '').replace(/\/$/, '')}/api/admin/upload`
const uploadHeaders = { Authorization: `Bearer ${auth.token}` }

async function loadDetail() { if (!isEdit.value) return; const { data } = await bannersApi.get(id.value); form.value = { ...form.value, ...data } }
async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      if (isEdit.value) { const payload = { ...form.value }; delete payload.id; await bannersApi.update(id.value, payload); ElMessage.success('更新成功') }
      else { await bannersApi.create(form.value); ElMessage.success('创建成功') }
      router.push('/app/banners')
    } finally { submitting.value = false }
  })
}
onMounted(loadDetail)
</script>

