<template>
  <div class="card">
    <div class="page-header">
      <el-page-header :content="isEdit ? '编辑分类' : '新增分类'" @back="$router.back()" />
    </div>
    <el-form :model="form" label-width="100px" ref="formRef">
      <el-row :gutter="12">
        <el-col :span="12">
          <el-form-item label="名称" prop="name" :rules="[{ required: true, message: '请输入名称' }]"><el-input v-model="form.name" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="排序"><el-input-number v-model="form.sort_order" :min="0" /></el-form-item>
        </el-col>
        <el-col :span="24">
          <el-form-item label="描述"><el-input type="textarea" v-model="form.description" :rows="3" /></el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="状态"><el-switch v-model="form.status" :active-value="1" :inactive-value="0" /></el-form-item>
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
import { categoriesApi } from '@/api/modules/categories'
import { ElMessage } from 'element-plus'

const route = useRoute()
const router = useRouter()
const id = computed(() => route.params.id)
const isEdit = computed(() => Boolean(id.value))
const formRef = ref()
const submitting = ref(false)
const form = ref({ name: '', description: '', sort_order: 0, status: 1 })

async function loadDetail() {
  if (!isEdit.value) return
  const { data } = await categoriesApi.get(id.value)
  form.value = { ...form.value, ...data }
}

async function onSubmit() {
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    submitting.value = true
    try {
      if (isEdit.value) {
        const payload = { ...form.value }
        delete payload.id
        await categoriesApi.update(id.value, payload)
        ElMessage.success('更新成功')
      } else {
        await categoriesApi.create(form.value)
        ElMessage.success('创建成功')
      }
      router.push('/app/categories')
    } finally { submitting.value = false }
  })
}

onMounted(loadDetail)
</script>

