<template>
  <el-card style="height:calc(100vh - 120px)">
    <template #header>
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div style="display:flex;align-items:center;gap:12px">
          <el-button @click="$router.back()"><el-icon><ArrowLeft /></el-icon>返回</el-button>
          <span style="font-size:16px;font-weight:500">配置编辑 - {{ node?.ip_address }}</span>
          <el-tag v-if="node?.status" :type="node.status==='online'?'success':'danger'">{{ node.status==='online'?'在线':'离线' }}</el-tag>
        </div>
        <div style="display:flex;gap:8px">
          <el-button @click="validateContent">验证语法</el-button>
          <el-button @click="showBackupsDialog=true">历史版本</el-button>
          <el-button type="primary" @click="pullConfig" :loading="pulling">拉取配置</el-button>
          <el-button type="success" @click="showPushDialog=true">推送配置</el-button>
        </div>
      </div>
    </template>
    <div style="height:calc(100vh - 280px);border:1px solid #dcdfe6;border-radius:4px;overflow:hidden">
      <vue-monaco-editor v-model:value="content" :language="language" :options="editorOptions" theme="vs-dark" />
    </div>
    <div style="margin-top:12px;display:flex;gap:24px;color:#909399;font-size:13px">
      <span>配置路径: {{ configPath }}</span>
      <span>配置类型: {{ node?.service?.config_type || 'yaml' }}</span>
    </div>
    
    <el-dialog v-model="showBackupsDialog" title="历史版本" width="800px">
      <el-table :data="backups" stripe>
        <el-table-column prop="version" label="版本" width="80" />
        <el-table-column prop="operation" label="操作类型" width="120"><template #default="{row}"><el-tag>{{ {pull:'拉取',push:'推送前备份'}[row.operation]||row.operation }}</el-tag></template></el-table-column>
        <el-table-column prop="operator" label="操作人" width="120" />
        <el-table-column prop="remark" label="备注" />
        <el-table-column prop="created_at" label="时间" width="180"><template #default="{row}">{{ new Date(row.created_at).toLocaleString() }}</template></el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{row}"><el-button size="small" @click="previewContent=row.content;showPreviewDialog=true">查看</el-button><el-button size="small" type="primary" @click="restoreBackup(row)">恢复</el-button></template>
        </el-table-column>
      </el-table>
    </el-dialog>
    
    <el-dialog v-model="showPreviewDialog" title="配置预览" width="800px">
      <vue-monaco-editor :value="previewContent" :language="language" :options="{...editorOptions,readOnly:true}" theme="vs-dark" style="height:400px" />
    </el-dialog>
    
    <el-dialog v-model="showPushDialog" title="推送前对比" width="95%" top="3vh" :close-on-click-modal="false" @opened="onPushDialogOpened" @closed="remoteContent=''">
      <div v-if="pushDiffLoading" style="text-align:center;padding:40px;color:#909399">正在获取远端配置...</div>
      <template v-else>
        <div class="push-diff-header">
          <span class="diff-label old">当前远端内容</span>
          <span class="diff-label new">待推送内容</span>
        </div>
        <div class="push-diff-editors">
          <vue-monaco-diff-editor
            class="diff-editor"
            theme="vs-dark"
            :language="language"
            :original="remoteContent"
            :modified="content"
            :options="{ ...editorOptions, readOnly: true }"
          />
        </div>
        <el-form :model="pushForm" label-width="100px" style="margin-top:16px">
          <el-form-item label="备注说明"><el-input v-model="pushForm.remark" placeholder="请输入本次修改说明" /></el-form-item>
          <el-form-item label="重启服务"><el-switch v-model="pushForm.restart_service" /></el-form-item>
          <el-form-item v-if="pushForm.restart_service" label="重启命令"><el-input v-model="pushForm.restart_command" placeholder="如: systemctl restart nginx" /></el-form-item>
        </el-form>
      </template>
      <template #footer>
        <el-button @click="showPushDialog=false">取消</el-button>
        <el-button type="primary" @click="pushConfig" :loading="pushing">确定推送</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VueMonacoEditor, VueMonacoDiffEditor } from '@guolao/vue-monaco-editor'
import api from '@/api'

const route = useRoute()
const nodeId = computed(() => Number(route.params.nodeId))
const node = ref<any>(null)
const serviceConfigType = ref<'yaml' | 'json'>('yaml')
const content = ref('')
const backups = ref<any[]>([])
const pulling = ref(false), pushing = ref(false)
const showBackupsDialog = ref(false), showPreviewDialog = ref(false), showPushDialog = ref(false)
const previewContent = ref('')
const remoteContent = ref('')
const pushDiffLoading = ref(false)
const pushForm = reactive({ remark: '', restart_service: false, restart_command: '' })
const configPath = computed(() => node.value?.config_path || node.value?.service_default_config_path || '')
const language = computed(() => (serviceConfigType.value === 'yaml' ? 'yaml' : 'json'))
const editorOptions = { minimap: { enabled: false }, fontSize: 14, lineNumbers: 'on' as const, scrollBeyondLastLine: false, automaticLayout: true, tabSize: 2 }

const fetchNode = async () => {
  // 节点信息本身只包含 service_id，这里再取一次服务用于拿到 config_type 和默认路径
  node.value = await api.get(`/nodes/${nodeId.value}`)
  if (node.value?.service_id) {
    const service: any = await api.get(`/services/${node.value.service_id}`)
    serviceConfigType.value = (service?.config_type || 'yaml').toLowerCase() === 'json' ? 'json' : 'yaml'
    // 将服务的默认路径挂到 node 上，便于展示
    if (!node.value.config_path && service?.default_config_path) {
      node.value.service_default_config_path = service.default_config_path
    }
  } else {
    serviceConfigType.value = 'yaml'
  }
}
const fetchBackups = async () => { backups.value = await api.get(`/configs/backups/${nodeId.value}`) }

const pullConfig = async () => {
  pulling.value = true
  try {
    const results: any = await api.post('/configs/pull', { node_ids: [nodeId.value] })
    if (results[0]?.success) { content.value = results[0].content; ElMessage.success('拉取成功'); fetchBackups() }
    else ElMessage.error(results[0]?.error || '拉取失败')
  } finally { pulling.value = false }
}

const validateContent = async () => {
  const result: any = await api.post('/configs/validate', { content: content.value, config_type: serviceConfigType.value })
  if (result.valid) ElMessage.success('配置语法正确')
  else result.errors.forEach((e: string) => ElMessage.error(e))
}

const onPushDialogOpened = async () => {
  pushDiffLoading.value = true
  remoteContent.value = ''
  try {
    const res: any = await api.post('/configs/diff', { node_ids: [nodeId.value] })
    const item = res?.configs?.find((c: any) => c.node_id === nodeId.value)
    remoteContent.value = item?.content ?? '(无法获取远端内容或当前为空)'
  } catch {
    remoteContent.value = '(获取远端内容失败)'
  } finally {
    pushDiffLoading.value = false
  }
}

const pushConfig = async () => {
  pushing.value = true
  try {
    const res: any = await api.post('/configs/push', { node_id: nodeId.value, content: content.value, ...pushForm })
    if (res?.success === true) {
      if (res?.error) {
        await ElMessageBox.alert(res.error, '推送成功，但重启未生效', { type: 'warning' })
      } else {
        ElMessage.success('推送成功')
      }
      showPushDialog.value = false
      fetchBackups()
    } else {
      await ElMessageBox.alert(res?.error || '推送结果异常', '推送失败', { type: 'error' })
    }
  } catch (err: any) {
    const msg = err?.response?.data?.detail || err?.message || '推送失败，请检查网络或稍后重试'
    await ElMessageBox.alert(msg, '推送失败', { type: 'error' })
  } finally {
    pushing.value = false
  }
}

const restoreBackup = async (backup: any) => {
  await ElMessageBox.confirm(`确定恢复到版本 ${backup.version}?`, '确认')
  await api.post('/configs/restore', { backup_id: backup.id })
  ElMessage.success('恢复成功'); await pullConfig(); showBackupsDialog.value = false
}

onMounted(() => { fetchNode(); fetchBackups() })
</script>

<style scoped>
.push-diff-header { display: flex; gap: 0; margin-bottom: 8px; }
.push-diff-header .diff-label { flex: 1; padding: 6px 12px; font-size: 13px; font-weight: 500; }
.push-diff-header .diff-label.old { background: #fef0f0; color: #f56c6c; border-radius: 4px 4px 0 0; margin-right: 4px; }
.push-diff-header .diff-label.new { background: #f0f9eb; color: #67c23a; border-radius: 4px 4px 0 0; margin-left: 4px; }
.push-diff-editors { display: flex; gap: 8px; height: 420px; border: 1px solid #dcdfe6; border-radius: 4px; overflow: hidden; }
.push-diff-editors .diff-editor { flex: 1; min-width: 0; }
</style>
