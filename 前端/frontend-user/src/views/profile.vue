<template>
  <div class="profile-page">
    <div class="card" style="padding:16px;">
      <h2>个人信息</h2>
      <div class="row">
        <el-upload :show-file-list="false" :auto-upload="false" accept="image/*" :on-change="onAvatarChange">
          <el-avatar :size="96" :src="avatarUrl" style="cursor:pointer" />
        </el-upload>
        <div class="info">
          <div class="name">{{ form.nickname || form.username }}</div>
          <div class="muted">{{ form.email }}</div>
          <div class="muted">注册时间：{{ fmt(form.created_at) }}</div>
        </div>
      </div>
      <el-form :model="form" label-width="120px" style="margin-top:16px;">
        <el-form-item label="昵称"><el-input v-model="form.nickname" /></el-form-item>
        <el-form-item label="性别">
          <el-select v-model="form.gender" placeholder="选择">
            <el-option label="未知" :value="0" />
            <el-option label="男" :value="1" />
            <el-option label="女" :value="2" />
          </el-select>
        </el-form-item>
        <el-form-item label="生日"><el-date-picker v-model="form.birthday" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" /></el-form-item>
        <el-form-item label="个性签名"><el-input v-model="form.signature" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="手机号"><el-input v-model="form.phone" /></el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="save">保存</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="card" style="padding:16px; margin-top:12px;">
      <h3>修改密码</h3>
      <el-form :model="pwd" label-width="120px" style="margin-top:8px;">
        <el-form-item label="原密码"><el-input v-model="pwd.old_password" type="password" show-password /></el-form-item>
        <el-form-item label="新密码"><el-input v-model="pwd.new_password" type="password" show-password /></el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="changing" @click="changePwd">修改密码</el-button>
        </el-form-item>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../store/user'
import { getProfile, updateProfile, changePassword, uploadAvatar } from '../api/user'
import { assetUrl } from '../api/http'

const user = useUserStore()
const form = ref({})
const saving = ref(false)
const pwd = ref({ old_password: '', new_password: '' })
const changing = ref(false)
const avatarUrl = computed(() => assetUrl(form.value?.avatar || ''))

async function load() { const { data } = await getProfile(); form.value = data || {}; user.setProfile(data) }
async function save() { saving.value = true; try { await updateProfile({ nickname: form.value.nickname, gender: form.value.gender, birthday: form.value.birthday, signature: form.value.signature, phone: form.value.phone }); ElMessage.success('保存成功'); load() } finally { saving.value = false } }
async function changePwd() { if(!pwd.value.old_password || !pwd.value.new_password) return; changing.value=true; try { await changePassword(pwd.value); ElMessage.success('修改成功'); pwd.value={ old_password:'', new_password: '' } } finally { changing.value=false } }
async function onAvatarChange(file) { try { await uploadAvatar(file.raw); ElMessage.success('上传成功'); load() } catch { ElMessage.error('上传失败') } }

onMounted(load)

function fmt(t){ return t?.replace('T',' ').split('.')[0] || '' }
</script>

<style scoped>
.row { display:flex; align-items:center; gap: 16px; }
.name { font-size: 18px; font-weight: 700; }
.muted { color: var(--theme-muted); }
</style>
