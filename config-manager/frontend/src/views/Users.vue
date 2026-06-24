<template>
  <el-card>
    <template #header>
      <div class="page-header">
        <span>用户管理</span>
        <div class="header-actions">
          <el-tag type="info">当前用户：{{ currentUserLabel }}</el-tag>
          <el-button type="primary" @click="openCreateDialog">新建用户</el-button>
        </div>
      </div>
    </template>

    <el-alert
      class="security-tip"
      title="新建或编辑用户只会更新用户资料，不会切换当前登录账号。当前账号密码请从右上角“修改密码”入口修改。"
      type="info"
      show-icon
      :closable="false"
    />

    <el-table :data="users" stripe row-key="id">
      <el-table-column prop="username" label="用户名">
        <template #default="{ row }">
          <span>{{ row.username }}</span>
          <el-tag v-if="isSelf(row)" size="small" type="success" class="self-tag">当前用户</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="full_name" label="姓名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column prop="role" label="角色" width="110">
        <template #default="{ row }">{{ roleLabel(row.role) }}</template>
      </el-table-column>
      <el-table-column prop="is_active" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'">{{ row.is_active ? '启用' : '禁用' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180">
        <template #default="{ row }">
          <el-button size="small" @click="editUser(row)">编辑</el-button>
          <el-button size="small" type="danger" :disabled="isSelf(row)" @click="deleteUser(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="showDialog"
      :title="editing ? '编辑用户' : '新建用户'"
      width="500px"
      :close-on-click-modal="false"
      @closed="resetForm"
    >
      <el-alert
        v-if="isEditingSelf"
        class="dialog-tip"
        title="正在编辑当前登录账号：这里只允许修改姓名和邮箱，密码请从右上角“修改密码”入口修改。"
        type="warning"
        show-icon
        :closable="false"
      />

      <el-form :model="form" label-width="80px" autocomplete="off">
        <el-form-item label="用户名" required>
          <el-input v-model="form.username" :disabled="!!editing" autocomplete="off" />
        </el-form-item>
        <el-form-item v-if="!isEditingSelf" label="密码" :required="!editing">
          <el-input
            v-model="form.password"
            type="password"
            :placeholder="editing ? '留空则不修改' : '请输入初始密码'"
            show-password
            autocomplete="new-password"
          />
        </el-form-item>
        <el-form-item label="姓名">
          <el-input v-model="form.full_name" autocomplete="off" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" autocomplete="off" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" placeholder="选择权限" :disabled="isEditingSelf">
            <el-option label="只读（仅查看）" value="readonly" />
            <el-option label="可修改（可编辑配置与资源）" value="editor" />
            <el-option label="管理员（含用户管理）" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态" v-if="editing">
          <el-switch v-model="form.is_active" :disabled="isEditingSelf" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="saveUser">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { computed, reactive, ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import { useUserStore } from '@/stores/user'

const users = ref<any[]>([])
const showDialog = ref(false)
const saving = ref(false)
const editing = ref<any>(null)
const userStore = useUserStore()

const form = reactive({
  username: '',
  password: '',
  full_name: '',
  email: '',
  role: 'editor' as 'readonly' | 'editor' | 'admin',
  is_active: true
})

const roleLabel = (role: string) => ({
  readonly: '只读',
  editor: '可修改',
  admin: '管理员',
  user: '可修改',
  viewer: '只读'
}[role] || role)

const currentUserLabel = computed(() => {
  const user = userStore.user
  if (!user) return '加载中'
  return `${user.username}（${roleLabel(user.role)}）`
})

const isEditingSelf = computed(() => !!editing.value && isSelf(editing.value))

const isSelf = (row: any) => !!userStore.user?.id && row?.id === userStore.user.id

const normalizeOptional = (value: string) => {
  const text = value?.trim()
  return text ? text : null
}

const resetForm = () => {
  editing.value = null
  Object.assign(form, {
    username: '',
    password: '',
    full_name: '',
    email: '',
    role: 'editor',
    is_active: true
  })
}

const openCreateDialog = () => {
  resetForm()
  showDialog.value = true
}

const fetchUsers = async () => {
  if (userStore.token && !userStore.user) {
    await userStore.fetchUser()
  }
  users.value = await api.get('/users')
}

const editUser = (row: any) => {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    password: '',
    full_name: row.full_name || '',
    email: row.email || '',
    role: row.role,
    is_active: row.is_active
  })
  showDialog.value = true
}

const buildPayload = () => {
  if (editing.value) {
    const data: any = {
      full_name: normalizeOptional(form.full_name),
      email: normalizeOptional(form.email)
    }
    if (!isEditingSelf.value) {
      data.role = form.role
      data.is_active = form.is_active
      if (form.password) data.password = form.password
    }
    return data
  }

  return {
    username: form.username.trim(),
    password: form.password,
    full_name: normalizeOptional(form.full_name),
    email: normalizeOptional(form.email),
    role: form.role
  }
}

const saveUser = async () => {
  if (!form.username.trim()) {
    ElMessage.warning('请填写用户名')
    return
  }
  if (!editing.value && !form.password) {
    ElMessage.warning('请填写密码')
    return
  }
  if (form.password && form.password.length < 6) {
    ElMessage.warning('密码至少 6 位')
    return
  }

  saving.value = true
  try {
    const data = buildPayload()
    if (editing.value) {
      await api.put(`/users/${editing.value.id}`, data)
    } else {
      await api.post('/users', data)
    }

    await userStore.fetchUser()
    await fetchUsers()
    showDialog.value = false
    ElMessage.success(editing.value ? '用户已更新，当前登录账号未切换' : '用户已创建，当前登录账号未切换')
  } finally {
    saving.value = false
  }
}

const deleteUser = async (row: any) => {
  if (isSelf(row)) {
    ElMessage.warning('不能删除当前登录账号')
    return
  }
  await ElMessageBox.confirm(`确定删除用户 ${row.username}？`, '确认删除', { type: 'warning' })
  await api.delete(`/users/${row.id}`)
  await fetchUsers()
  ElMessage.success('删除成功')
}

onMounted(fetchUsers)
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}
.security-tip {
  margin-bottom: 16px;
}
.dialog-tip {
  margin-bottom: 16px;
}
.self-tag {
  margin-left: 8px;
}
</style>
