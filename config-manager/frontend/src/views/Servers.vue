<template>
  <el-card>
    <template #header>
      <div style="display:flex;justify-content:space-between;align-items:center">
        <span>服务器管理</span>
        <el-button type="primary" @click="openCreate">新建服务器</el-button>
      </div>
    </template>

    <el-table :data="servers" stripe>
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="ip_address" label="IP 地址" />
      <el-table-column prop="ssh_port" label="SSH 端口" width="100" />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="row.status === 'online' ? 'success' : row.status === 'offline' ? 'danger' : 'info'">
            {{ row.status || 'unknown' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="180">
        <template #default="{ row }">
          {{ new Date(row.created_at).toLocaleString() }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="220">
        <template #default="{ row }">
          <el-button size="small" @click="openEdit(row)">编辑</el-button>
          <el-button size="small" @click="testConnection(row)">测试连接</el-button>
          <el-button size="small" type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="showDialog" :title="editing ? '编辑服务器' : '新建服务器'" width="600px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="如 生产机-1" />
        </el-form-item>
        <el-form-item label="IP 地址" required>
          <el-input v-model="form.ip_address" placeholder="如 192.168.1.10" :disabled="!!editing" />
        </el-form-item>
        <el-form-item label="SSH 端口">
          <el-input-number v-model="form.ssh_port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item label="SSH 凭证">
          <el-select v-model="form.credential_id" placeholder="选择凭证">
            <el-option v-for="c in credentials" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const servers = ref<any[]>([])
const credentials = ref<any[]>([])
const showDialog = ref(false)
const editing = ref<any>(null)
const form = reactive({
  name: '',
  ip_address: '',
  ssh_port: 22,
  credential_id: null as number | null
})

const fetchServers = async () => {
  servers.value = await api.get('/servers')
}

const fetchCredentials = async () => {
  credentials.value = await api.get('/credentials')
}

const resetForm = () => {
  Object.assign(form, {
    name: '',
    ip_address: '',
    ssh_port: 22,
    credential_id: null
  })
}

const openCreate = () => {
  editing.value = null
  resetForm()
  showDialog.value = true
}

const openEdit = (row: any) => {
  editing.value = row
  Object.assign(form, {
    name: row.name,
    ip_address: row.ip_address,
    ssh_port: row.ssh_port,
    credential_id: row.credential_id
  })
  showDialog.value = true
}

const save = async () => {
  if (!form.name || !form.ip_address) {
    ElMessage.warning('请填写名称和 IP 地址')
    return
  }
  if (!form.credential_id) {
    ElMessage.warning('请选择 SSH 凭证（其中包含用户名和私钥）')
    return
  }
  if (editing.value) {
    await api.put(`/servers/${editing.value.id}`, form)
  } else {
    await api.post('/servers', form)
  }
  showDialog.value = false
  editing.value = null
  resetForm()
  fetchServers()
}

const remove = async (row: any) => {
  await ElMessageBox.confirm('确定删除该服务器？\n（不会删除已关联的配置备份记录）', '确认')
  await api.delete(`/servers/${row.id}`)
  fetchServers()
}

const testConnection = async (row: any) => {
  const res: any = await api.post(`/servers/${row.id}/test-connection`)
  if (res.success) ElMessage.success(res.message || '连接成功')
  else ElMessage.error(res.message || '连接失败')
}

onMounted(() => {
  fetchServers()
  fetchCredentials()
})
</script>

