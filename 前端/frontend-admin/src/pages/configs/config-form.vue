<template>
  <div class="card">
    <div class="page-header">
      <el-page-header :content="isEdit ? '编辑配置' : '新增配置'" @back="$router.back()" />
    </div>
    <el-form :model="form" label-width="100px" ref="formRef">
      <el-row :gutter="12">
        <el-col :span="12"><el-form-item label="配置键" prop="config_key" :rules="[{ required: true, message: '请输入配置键' }]"><el-input v-model="form.config_key" :disabled="isEdit" /></el-form-item></el-col>
        <el-col :span="12"><el-form-item label="类型"><el-input v-model="form.config_type" /></el-form-item></el-col>
        <el-col :span="24"><el-form-item label="配置值"><el-input type="textarea" v-model="form.config_value" :rows="4" /></el-form-item></el-col>
        <el-col :span="24"><el-form-item label="说明"><el-input v-model="form.description" /></el-form-item></el-col>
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
import { configsApi } from '@/api/modules/configs'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const isEdit = computed(() => Boolean(id.value))
const formRef = ref()
const submitting = ref(false)
const form = ref({ config_key: '', config_value: '', config_type: '', description: '' })

async function loadDetail() { if (!isEdit.value) return; const { data } = await configsApi.get(id.value); form.value = { ...form.value, ...data } }
async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      if (isEdit.value) { const payload = { ...form.value }; delete payload.id; await configsApi.update(id.value, payload); ElMessage.success('更新成功') }
      else { await configsApi.create(form.value); ElMessage.success('创建成功') }
      router.push('/app/configs')
    } finally { submitting.value = false }
  })
}
onMounted(loadDetail)
</script>

