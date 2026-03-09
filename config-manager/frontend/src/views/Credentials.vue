<template>
  <el-card>
    <template #header><div style="display:flex;justify-content:space-between;align-items:center"><span>SSH凭证管理</span><el-button type="primary" @click="showDialog=true">新建凭证</el-button></div></template>
    <el-table :data="credentials" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="description" label="描述" />
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="created_at" label="创建时间"><template #default="{row}">{{ new Date(row.created_at).toLocaleString() }}</template></el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{row}"><el-button size="small" @click="editCredential(row)">编辑</el-button><el-button size="small" type="danger" @click="deleteCredential(row)">删除</el-button></template>
      </el-table-column>
    </el-table>
    
    <el-dialog v-model="showDialog" :title="editing?'编辑凭证':'新建凭证'" width="600px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="名称" required><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" /></el-form-item>
        <el-form-item label="用户名" required><el-input v-model="form.username" /></el-form-item>
        <el-form-item label="私钥" :required="!editing"><el-input v-model="form.private_key" type="textarea" :rows="6" :placeholder="editing?'留空则不修改':'粘贴SSH私钥内容'" /></el-form-item>
        <el-form-item label="私钥密码"><el-input v-model="form.passphrase" type="password" :placeholder="editing?'留空则不修改':'如果私钥有密码则填写'" /></el-form-item>
        <el-form-item label="Sudo密码"><el-input v-model="form.sudo_password" type="password" :placeholder="editing?'留空则不修改':'用于执行sudo命令'" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showDialog=false">取消</el-button><el-button type="primary" @click="saveCredential">保存</el-button></template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const credentials = ref<any[]>([])
const showDialog = ref(false), editing = ref<any>(null)
const form = reactive({ name: '', description: '', username: '', private_key: '', passphrase: '', sudo_password: '' })

const fetchCredentials = async () => { credentials.value = await api.get('/credentials') }
const editCredential = (row: any) => { editing.value = row; Object.assign(form, { name: row.name, description: row.description, username: row.username, private_key: '', passphrase: '', sudo_password: '' }); showDialog.value = true }
const saveCredential = async () => {
  if (!form.name || !form.username) { ElMessage.warning('请填写必填项'); return }
  if (!editing.value && !form.private_key) { ElMessage.warning('请填写私钥'); return }
  const data: any = { ...form }
  if (editing.value) { if (!data.private_key) delete data.private_key; if (!data.passphrase) delete data.passphrase; if (!data.sudo_password) delete data.sudo_password; await api.put(`/credentials/${editing.value.id}`, data) }
  else await api.post('/credentials', data)
  showDialog.value = false; editing.value = null; Object.assign(form, { name: '', description: '', username: '', private_key: '', passphrase: '', sudo_password: '' }); fetchCredentials()
}
const deleteCredential = async (row: any) => { await ElMessageBox.confirm('确定删除该凭证？', '确认'); await api.delete(`/credentials/${row.id}`); fetchCredentials() }

onMounted(fetchCredentials)
</script>
