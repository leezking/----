<template>
  <el-card>
    <template #header><div style="display:flex;justify-content:space-between;align-items:center"><span>用户管理</span><el-button type="primary" @click="showDialog=true">新建用户</el-button></div></template>
    <el-table :data="users" stripe>
      <el-table-column prop="username" label="用户名" />
      <el-table-column prop="full_name" label="姓名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column prop="role" label="角色" width="100">
        <template #default="{ row }">{{ roleLabel(row.role) }}</template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态"><template #default="{row}"><el-tag :type="row.is_active?'success':'danger'">{{ row.is_active?'启用':'禁用' }}</el-tag></template></el-table-column>
      <el-table-column label="操作" width="150">
        <template #default="{row}"><el-button size="small" @click="editUser(row)">编辑</el-button><el-button size="small" type="danger" @click="deleteUser(row)">删除</el-button></template>
      </el-table-column>
    </el-table>
    
    <el-dialog v-model="showDialog" :title="editing?'编辑用户':'新建用户'" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="用户名" required><el-input v-model="form.username" :disabled="!!editing" /></el-form-item>
        <el-form-item label="密码" :required="!editing"><el-input v-model="form.password" type="password" :placeholder="editing?'留空则不修改':''" /></el-form-item>
        <el-form-item label="姓名"><el-input v-model="form.full_name" /></el-form-item>
        <el-form-item label="邮箱"><el-input v-model="form.email" /></el-form-item>
        <el-form-item label="角色"><el-select v-model="form.role" placeholder="选择权限"><el-option label="只读（仅查看）" value="readonly" /><el-option label="可修改（可编辑配置与资源）" value="editor" /><el-option label="管理员（含用户管理）" value="admin" /></el-select></el-form-item>
        <el-form-item label="状态" v-if="editing"><el-switch v-model="form.is_active" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showDialog=false">取消</el-button><el-button type="primary" @click="saveUser">保存</el-button></template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const users = ref<any[]>([])
const showDialog = ref(false), editing = ref<any>(null)
const form = reactive({ username: '', password: '', full_name: '', email: '', role: 'editor' as 'readonly'|'editor'|'admin', is_active: true })
const roleLabel = (role: string) => ({ readonly: '只读', editor: '可修改', admin: '管理员', user: '可修改', viewer: '只读' }[role] || role)

const fetchUsers = async () => { users.value = await api.get('/users') }
const editUser = (row: any) => { editing.value = row; Object.assign(form, { username: row.username, password: '', full_name: row.full_name, email: row.email, role: row.role, is_active: row.is_active }); showDialog.value = true }
const saveUser = async () => {
  if (!form.username) { ElMessage.warning('请填写用户名'); return }
  if (!editing.value && !form.password) { ElMessage.warning('请填写密码'); return }
  const data: any = { ...form }
  if (!data.password) delete data.password
  if (editing.value) await api.put(`/users/${editing.value.id}`, data)
  else await api.post('/users', data)
  showDialog.value = false; editing.value = null; Object.assign(form, { username: '', password: '', full_name: '', email: '', role: 'user', is_active: true }); fetchUsers()
}
const deleteUser = async (row: any) => { await ElMessageBox.confirm('确定删除该用户？', '确认'); await api.delete(`/users/${row.id}`); fetchUsers() }

onMounted(fetchUsers)
</script>
