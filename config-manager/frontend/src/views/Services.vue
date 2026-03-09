<template>
  <div>
    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center">
          <span>服务管理</span>
          <div style="display:flex;gap:8px;align-items:center">
            <el-button :loading="refreshing" @click="refreshStatus">
              <el-icon><Refresh /></el-icon>
              刷新状态
            </el-button>
            <el-button @click="showGroupDialog=true">新建分组</el-button>
            <el-button type="primary" @click="showServiceDialog=true">新建服务</el-button>
          </div>
        </div>
      </template>
      <div v-for="group in groups" :key="group.id" style="margin-bottom:24px">
        <div style="display:flex;align-items:center;gap:12px;padding:12px;background:#f5f7fa;border-radius:6px;margin-bottom:12px">
          <span style="font-size:16px;font-weight:500">{{ group.name }}</span>
          <span style="color:#909399;flex:1">{{ group.description }}</span>
          <el-button size="small" @click="editGroup(group)">编辑</el-button>
          <el-button size="small" type="danger" @click="deleteGroup(group)">删除</el-button>
        </div>
        <div class="service-list">
          <div v-for="service in group.services" :key="service.id" class="service-item">
            <div class="service-header">
              <div class="service-header-main" @click="toggleService(service)">
                <el-icon class="service-toggle-icon">
                  <ArrowRight v-if="!isServiceExpanded(service)" />
                  <ArrowDown v-else />
                </el-icon>
                <span class="service-name">{{ service.name }}</span>
                <span class="service-meta">
                  <el-tag size="small" :type="getServiceStats(service).offline === 0 ? 'success' : getServiceStats(service).online === 0 ? 'danger' : 'warning'">
                    {{ getServiceStats(service).online }}/{{ getServiceStats(service).total }} 在线
                  </el-tag>
                  <span v-if="service.nodes?.length" class="service-node-count">{{ service.nodes.length }} 节点</span>
                  <span class="service-config-type">{{ service.config_type.toUpperCase() }}</span>
                </span>
              </div>
              <div class="service-header-actions">
                <el-button size="small" text @click.stop="openAttachServers(service)">关联服务器</el-button>
                <el-dropdown>
                  <el-button size="small" @click.stop>更多<el-icon><ArrowDown /></el-icon></el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item @click="editService(service)">编辑服务</el-dropdown-item>
                      <el-dropdown-item @click="cloneService(service)">克隆为新服务</el-dropdown-item>
                      <el-dropdown-item @click="addNode(service)">添加服务器</el-dropdown-item>
                      <el-dropdown-item divided @click="deleteService(service)"><span style="color:#f56c6c">删除服务</span></el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>
            </div>
            <transition name="service-expand">
              <div v-show="isServiceExpanded(service)" class="service-body">
                <div v-for="node in service.nodes" :key="node.id" class="service-node">
                  <span :style="{width:'8px',height:'8px',borderRadius:'50%',background:node.status==='online'?'#67c23a':node.status==='offline'?'#f56c6c':'#909399'}"></span>
                  <span class="service-node-ip">
                    {{ node.ip_address }}<span v-if="node.monitor_type==='tcp' && node.monitor_port">:{{ node.monitor_port }}</span>
                  </span>
                  <span v-if="node.name" class="service-node-name">{{ node.name }}</span>
                  <span class="service-node-monitor">
                    （TCP{{ node.monitor_port ? ' '+node.monitor_port : ' '+node.ssh_port }}）
                  </span>
                  <div class="service-node-actions">
                    <el-button size="small" type="primary" @click="$router.push(`/config/${node.id}`)">编辑配置</el-button>
                    <el-button size="small" @click="editNode(node)">实例设置</el-button>
                    <el-button size="small" type="danger" text @click="deleteNode(node)">删除</el-button>
                  </div>
                </div>
                <div v-if="!service.nodes?.length" class="service-node-empty">
                  <p>暂无关联服务器，可以从“服务器管理”中已配置的机器里勾选，或手动添加</p>
                  <el-button size="small" @click="openAttachServers(service)">从服务器选择</el-button>
                  <el-button type="primary" size="small" @click="addNode(service)"><el-icon><Plus /></el-icon> 手动添加</el-button>
                </div>
              </div>
            </transition>
          </div>
        </div>
      </div>
      <el-empty v-if="!groups.length" description="暂无服务分组" />
    </el-card>
    
    <el-dialog v-model="showGroupDialog" :title="editingGroup?'编辑分组':'新建分组'" width="500px">
      <el-form :model="groupForm" label-width="80px">
        <el-form-item label="名称" required><el-input v-model="groupForm.name" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="groupForm.description" type="textarea" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showGroupDialog=false">取消</el-button><el-button type="primary" @click="saveGroup">保存</el-button></template>
    </el-dialog>
    
    <el-dialog v-model="showServiceDialog" :title="editingService?'编辑服务':'新建服务'" width="600px">
      <el-form :model="serviceForm" label-width="100px">
        <el-form-item label="所属分组" required><el-select v-model="serviceForm.group_id" placeholder="选择分组"><el-option v-for="g in groups" :key="g.id" :label="g.name" :value="g.id" /></el-select></el-form-item>
        <el-form-item label="服务名称" required><el-input v-model="serviceForm.name" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="serviceForm.description" type="textarea" /></el-form-item>
        <el-form-item label="配置类型"><el-select v-model="serviceForm.config_type"><el-option label="YAML" value="yaml" /><el-option label="JSON" value="json" /></el-select></el-form-item>
        <el-form-item label="默认配置路径"><el-input v-model="serviceForm.default_config_path" placeholder="/etc/app/config.yaml" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showServiceDialog=false">取消</el-button><el-button type="primary" @click="saveService">保存</el-button></template>
    </el-dialog>
    
    <el-dialog v-model="showNodeDialog" :title="editingNode?'编辑服务在服务器上的实例':'添加服务在服务器上的实例'" width="600px">
      <el-form :model="nodeForm" label-width="100px">
        <el-form-item label="实例名称"><el-input v-model="nodeForm.name" placeholder="可选，如 web-1, node-1" /></el-form-item>
        <el-form-item label="IP 地址" required><el-input v-model="nodeForm.ip_address" placeholder="如 192.168.1.10" /></el-form-item>
        <el-form-item label="SSH端口"><el-input-number v-model="nodeForm.ssh_port" :min="1" :max="65535" /></el-form-item>
        <el-form-item label="SSH凭证" required><el-select v-model="nodeForm.credential_id" placeholder="选择凭证"><el-option v-for="c in credentials" :key="c.id" :label="c.name" :value="c.id" /></el-select></el-form-item>
        <el-form-item label="监控端口"><el-input-number v-model="nodeForm.monitor_port" :min="1" :max="65535" :placeholder="'留空则使用 SSH 端口 '+nodeForm.ssh_port" /></el-form-item>
        <el-form-item label="配置文件路径"><el-input v-model="nodeForm.config_path" placeholder="留空则使用上方服务的默认路径" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="showNodeDialog=false">取消</el-button><el-button type="primary" @click="saveNode">保存</el-button></template>
    </el-dialog>

    <el-dialog v-model="showAttachDialog" title="从服务器选择" width="700px">
      <el-row :gutter="16">
        <el-col :span="16">
          <el-table :data="servers" @selection-change="onServerSelectionChange" height="320">
            <el-table-column type="selection" width="50" />
            <el-table-column prop="name" label="名称" />
            <el-table-column prop="ip_address" label="IP 地址" />
            <el-table-column prop="ssh_port" label="SSH 端口" width="100" />
          </el-table>
        </el-col>
        <el-col :span="8">
          <el-form :model="attachForm" label-width="90px">
            <el-form-item label="监控端口">
              <el-input-number v-model="attachForm.monitor_port" :min="1" :max="65535" placeholder="留空则使用各自 SSH 端口" />
            </el-form-item>
            <p style="font-size:12px;color:#909399;line-height:1.5;">
              以上监控端口会作为默认值，应用到本次选中的所有服务器实例上，后续仍可在服务列表中逐个修改。
            </p>
          </el-form>
        </el-col>
      </el-row>
      <template #footer>
        <el-button @click="showAttachDialog=false">取消</el-button>
        <el-button type="primary" @click="attachServers">确认关联</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, ArrowRight, ArrowDown } from '@element-plus/icons-vue'
import api from '@/api'

const groups = ref<any[]>([])
const credentials = ref<any[]>([])
const servers = ref<any[]>([])
const showGroupDialog = ref(false), editingGroup = ref<any>(null)
const groupForm = reactive({ name: '', description: '' })
const showServiceDialog = ref(false), editingService = ref<any>(null)
const serviceForm = reactive({ group_id: null as number|null, name: '', description: '', config_type: 'yaml', default_config_path: '' })
const showNodeDialog = ref(false), editingNode = ref<any>(null), currentService = ref<any>(null)
const showAttachDialog = ref(false)
const nodeForm = reactive({ name: '', ip_address: '', ssh_port: 22, credential_id: null as number|null, monitor_port: null as number|null, config_path: '' })
const attachForm = reactive({ monitor_port: null as number|null })
const selectedServerIds = ref<number[]>([])
const refreshing = ref(false)
const expandedServiceIds = ref<number[]>([])

/** 先调用监控刷新接口更新所有节点状态，再重新拉取列表，这样页面上的状态会显示为 online/offline */
const refreshStatus = async () => {
  refreshing.value = true
  try {
    await api.post('/monitor/refresh')
    await fetchGroups()
    ElMessage.success('状态已刷新')
  } catch (e) {
    ElMessage.error('刷新失败')
  } finally {
    refreshing.value = false
  }
}

const fetchGroups = async () => { groups.value = await api.get('/services/groups') }
const fetchCredentials = async () => { credentials.value = await api.get('/credentials') }
const fetchServers = async () => { servers.value = await api.get('/servers') }

const editGroup = (g: any) => { editingGroup.value = g; groupForm.name = g.name; groupForm.description = g.description; showGroupDialog.value = true }
const saveGroup = async () => {
  if (!groupForm.name) { ElMessage.warning('请输入分组名称'); return }
  if (editingGroup.value) await api.put(`/services/groups/${editingGroup.value.id}`, groupForm)
  else await api.post('/services/groups', groupForm)
  showGroupDialog.value = false; editingGroup.value = null; Object.assign(groupForm, { name: '', description: '' }); fetchGroups()
}
const deleteGroup = async (g: any) => { await ElMessageBox.confirm('确定删除该分组？', '确认'); await api.delete(`/services/groups/${g.id}`); fetchGroups() }

const isServiceExpanded = (s: any) => expandedServiceIds.value.includes(s.id)
const toggleService = (s: any) => {
  const id = s.id
  if (expandedServiceIds.value.includes(id)) {
    expandedServiceIds.value = expandedServiceIds.value.filter(x => x !== id)
  } else {
    expandedServiceIds.value.push(id)
  }
}

const getServiceStats = (s: any) => {
  const total = Array.isArray(s.nodes) ? s.nodes.length : 0
  let online = 0
  let offline = 0
  if (Array.isArray(s.nodes)) {
    s.nodes.forEach((n: any) => {
      if (n.status === 'online') online++
      else if (n.status === 'offline') offline++
    })
  }
  return { total, online, offline }
}

const editService = (s: any) => { editingService.value = s; Object.assign(serviceForm, { group_id: s.group_id, name: s.name, description: s.description, config_type: s.config_type, default_config_path: s.default_config_path }); showServiceDialog.value = true }
const cloneService = (s: any) => {
  editingService.value = null
  Object.assign(serviceForm, {
    group_id: s.group_id,
    name: s.name + ' - 副本',
    description: s.description,
    config_type: s.config_type,
    default_config_path: s.default_config_path
  })
  showServiceDialog.value = true
}
const saveService = async () => {
  if (!serviceForm.name || !serviceForm.group_id) { ElMessage.warning('请填写必填项'); return }
  if (editingService.value) await api.put(`/services/${editingService.value.id}`, serviceForm)
  else await api.post('/services', serviceForm)
  showServiceDialog.value = false; editingService.value = null; Object.assign(serviceForm, { group_id: null, name: '', description: '', config_type: 'yaml', default_config_path: '' }); fetchGroups()
}
const deleteService = async (s: any) => { await ElMessageBox.confirm('确定删除该服务？', '确认'); await api.delete(`/services/${s.id}`); fetchGroups() }

const addNode = (s: any) => {
  currentService.value = s
  editingNode.value = null
  Object.assign(nodeForm, { name: '', ip_address: '', ssh_port: 22, credential_id: null, monitor_port: null, config_path: '' })
  showNodeDialog.value = true
}
const openAttachServers = async (s: any) => {
  currentService.value = s
  selectedServerIds.value = []
  Object.assign(attachForm, { monitor_port: null })
  if (!servers.value.length) await fetchServers()
  showAttachDialog.value = true
}
const onServerSelectionChange = (rows: any[]) => {
  selectedServerIds.value = rows.map(r => r.id)
}
const attachServers = async () => {
  if (!currentService.value) return
  if (!selectedServerIds.value.length) { ElMessage.warning('请至少选择一台服务器'); return }
  await api.post(`/servers/service/${currentService.value.id}/attach`, {
    server_ids: selectedServerIds.value,
    monitor_type: attachForm.monitor_type,
    monitor_port: attachForm.monitor_port
  })
  showAttachDialog.value = false
  await fetchGroups()
}
const editNode = (n: any) => { editingNode.value = n; Object.assign(nodeForm, n); showNodeDialog.value = true }
const saveNode = async () => {
  if (!nodeForm.ip_address || !nodeForm.credential_id) { ElMessage.warning('请填写必填项'); return }
  if (editingNode.value) await api.put(`/nodes/${editingNode.value.id}`, nodeForm)
  else await api.post(`/nodes/service/${currentService.value.id}`, nodeForm)
  showNodeDialog.value = false; fetchGroups()
}
const deleteNode = async (n: any) => { await ElMessageBox.confirm('确定移除该服务器实例？', '确认'); await api.delete(`/nodes/${n.id}`); fetchGroups() }

onMounted(async () => {
  await refreshStatus()
  fetchCredentials()
  fetchServers()
})
</script>

<style scoped>
.service-list {
  padding-left: 20px;
}
.service-item {
  border: 1px solid #ebeef5;
  border-radius: 6px;
  margin-bottom: 10px;
  background: #fff;
}
.service-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 10px;
}
.service-header-main {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}
.service-toggle-icon {
  color: #909399;
}
.service-name {
  font-size: 14px;
  font-weight: 500;
}
.service-meta {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-left: 12px;
  font-size: 12px;
  color: #909399;
}
.service-node-count {
  padding: 1px 6px;
  border-radius: 10px;
  background: #f4f4f5;
}
.service-config-type {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 10px;
  border: 1px solid #dcdfe6;
}
.service-header-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}
.service-body {
  padding: 6px 10px 8px 30px;
  border-top: 1px solid #ebeef5;
}
.service-node {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 6px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 4px;
}
.service-node-ip {
  font-family: monospace;
  font-weight: 500;
}
.service-node-name,
.service-node-monitor {
  font-size: 12px;
  color: #909399;
}
.service-node-actions {
  margin-left: auto;
  display: flex;
  align-items: center;
  gap: 4px;
}
.service-node-empty {
  text-align: center;
  padding: 16px;
  background: #fafafa;
  border-radius: 4px;
  border: 1px dashed #dcdfe6;
  font-size: 13px;
  color: #909399;
}
.service-expand-enter-active,
.service-expand-leave-active {
  transition: all 0.18s ease;
}
.service-expand-enter-from,
.service-expand-leave-to {
  max-height: 0;
  opacity: 0;
}
.service-expand-enter-to,
.service-expand-leave-from {
  max-height: 600px;
  opacity: 1;
}
</style>
