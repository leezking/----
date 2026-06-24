<template>
  <el-card style="height:calc(100vh - 120px)">
    <template #header>
      <div style="display:flex;justify-content:space-between;align-items:center">
        <div style="display:flex;align-items:center;gap:12px">
          <el-button @click="$router.back()"><el-icon><ArrowLeft /></el-icon>返回</el-button>
          <span style="font-size:16px;font-weight:500">配置编辑 - {{ activeNode?.ip_address }}</span>
          <el-tag v-if="activeNode?.status" :type="activeNode.status==='online'?'success':'danger'">{{ activeNode.status==='online'?'在线':'离线' }}</el-tag>
          <el-tag v-if="activeNode?.last_deploy_at" size="small" type="info">最后推送: {{ formatDateTime(activeNode.last_deploy_at) }}</el-tag>
        </div>
        <div style="display:flex;gap:8px;align-items:center">
          <el-button @click="validateContent">验证语法</el-button>
          <el-button @click="openBackupsDialog">历史版本</el-button>
          <el-button type="primary" @click="pullConfig" :loading="pulling">拉取当前</el-button>
          <el-button @click="pullSelected" :loading="pulling" :disabled="!selectedNodeIds.length">拉取选中</el-button>
          <el-button type="success" @click="showPushDialog=true" :disabled="!activeNodeId">推送当前</el-button>
          <el-button
            type="success"
            plain
            @click="pushSelected"
            :loading="pushingSelected"
            :disabled="!selectedNodeIds.length"
          >
            推送选中
          </el-button>
        </div>
      </div>
    </template>

    <el-container style="height:calc(100vh - 280px);border:1px solid #dcdfe6;border-radius:4px;overflow:hidden">
      <el-aside width="340px" style="border-right:1px solid #dcdfe6;padding:12px;overflow:auto;background:#fcfcfd">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
          <span style="font-size:14px;font-weight:600">服务节点</span>
          <el-tag size="small" type="info" v-if="serviceNodes.length">{{ selectedNodeIds.length }}/{{ serviceNodes.length }} 选中</el-tag>
        </div>

        <div v-if="!serviceNodes.length" style="color:#909399;font-size:13px;padding:12px 0">
          暂无节点
        </div>

        <el-checkbox-group v-model="selectedNodeIds">
          <div
            v-for="n in serviceNodes"
            :key="n.id"
            class="node-row"
            :class="{ active: n.id === activeNodeId }"
            @click="setActiveNode(n.id)"
          >
            <div style="display:flex;align-items:flex-start;gap:10px">
              <el-checkbox :label="n.id" @click.stop />
            <div style="flex:1;min-width:0">
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                <span style="font-weight:600;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:170px">
                  {{ n.name ? n.name : n.ip_address }}
                </span>
                <el-tag size="small" v-if="n.status" :type="n.status==='online'?'success':'danger'">
                  {{ n.status==='online'?'在线':'离线' }}
                </el-tag>
              </div>

              <div style="margin-top:6px;color:#909399;font-size:12px;display:flex;gap:10px;flex-wrap:wrap">
                <span v-if="n.last_deploy_at">最后推送: {{ formatDateTime(n.last_deploy_at) }}</span>
                <span v-else>最后推送: -</span>
                <span v-if="isNodeDirty(n.id)" style="color:#f56c6c;font-weight:600">未保存</span>
              </div>
            </div>
            </div>
          </div>
        </el-checkbox-group>

        <div style="margin-top:12px;display:flex;gap:8px">
          <el-button size="small" @click="selectAllNodes" :disabled="!serviceNodes.length">全选</el-button>
          <el-button size="small" @click="clearSelectedNodes" :disabled="!selectedNodeIds.length">清空</el-button>
          <el-button size="small" @click="pullSelected" :loading="pulling" :disabled="!selectedNodeIds.length" type="primary">
            批量拉取
          </el-button>
        </div>
      </el-aside>

      <el-main style="padding:12px;display:flex;flex-direction:column;gap:12px;overflow:hidden">
        <div style="flex:1;border:1px solid #dcdfe6;border-radius:4px;overflow:hidden">
          <vue-monaco-editor v-model:value="content" :language="language" :options="editorOptions" theme="vs-dark" />
        </div>

        <div style="display:flex;gap:24px;color:#909399;font-size:13px">
          <span>配置路径: {{ activeConfigPath }}</span>
          <span>配置类型: {{ serviceConfigType }}</span>
        </div>
      </el-main>
    </el-container>

    <el-dialog v-model="showBackupsDialog" title="历史版本" width="800px">
      <el-table :data="backups" stripe>
        <el-table-column prop="version" label="版本" width="80" />
        <el-table-column prop="operation" label="操作类型" width="120">
          <template #default="{row}">
            <el-tag>{{ {pull:'拉取',push:'推送前备份'}[row.operation]||row.operation }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="operator" label="操作人" width="120" />
        <el-table-column prop="remark" label="备注" />
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{row}">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{row}">
            <el-button size="small" @click="previewContent=row.content;showPreviewDialog=true">查看</el-button>
            <el-button size="small" type="primary" @click="restoreBackup(row)">恢复</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog v-model="showPreviewDialog" title="配置预览" width="800px">
      <vue-monaco-editor :value="previewContent" :language="language" :options="{...editorOptions,readOnly:true}" theme="vs-dark" style="height:400px" />
    </el-dialog>

    <el-dialog
      v-model="showPushDialog"
      title="推送前对比"
      width="95%"
      top="3vh"
      :close-on-click-modal="false"
      @opened="onPushDialogOpened"
      @closed="remoteContent=''"
    >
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
import { ref, computed, reactive, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { VueMonacoEditor, VueMonacoDiffEditor } from '@guolao/vue-monaco-editor'
import api from '@/api'
import { formatApiError } from '@/utils/apiError'

const route = useRoute()
const nodeIdFromRoute = computed(() => Number(route.params.nodeId))
const node = ref<any>(null)
const service = ref<any>(null)
const serviceNodes = ref<any[]>([])
const activeNodeId = ref<number>(nodeIdFromRoute.value)
const selectedNodeIds = ref<number[]>([])
const serviceConfigType = ref<'yaml' | 'json'>('yaml')

const content = ref('')
const backups = ref<any[]>([])
const pulling = ref(false), pushing = ref(false)
const pushingSelected = ref(false)
const showBackupsDialog = ref(false), showPreviewDialog = ref(false), showPushDialog = ref(false)
const previewContent = ref('')
const remoteContent = ref('')
const pushDiffLoading = ref(false)
const pushForm = reactive({ remark: '', restart_service: false, restart_command: '' })
const language = computed(() => (serviceConfigType.value === 'yaml' ? 'yaml' : 'json'))
const editorOptions = { minimap: { enabled: false }, fontSize: 14, lineNumbers: 'on' as const, scrollBeyondLastLine: false, automaticLayout: true, tabSize: 2 }

type DraftState = { original: string; draft: string; hasPulled: boolean }
const drafts = reactive<Record<number, DraftState>>({})
const isProgrammaticUpdate = ref(false)

const activeNode = computed(() => {
  return serviceNodes.value.find(n => n.id === activeNodeId.value) || node.value
})

const activeConfigPath = computed(() => {
  return activeNode.value?.config_path || service.value?.default_config_path || ''
})

const formatDateTime = (v: any) => {
  if (!v) return '-'
  try { return new Date(v).toLocaleString() } catch { return '-' }
}

const isNodeDirty = (nid: number) => {
  const d = drafts[nid]
  return !!d?.hasPulled && d.draft !== d.original
}

const loadActiveContent = () => {
  const d = drafts[activeNodeId.value]
  isProgrammaticUpdate.value = true
  content.value = d?.draft ?? ''
  isProgrammaticUpdate.value = false
}

const setActiveNode = async (nid: number) => {
  if (!nid) return
  activeNodeId.value = nid
  const d = drafts[nid]
  // 未拉取过的节点：切换后自动静默拉取，减少“点开-拉取”的来回操作
  if (!d || !d.hasPulled) {
    await pullNodes([nid], { silent: true })
  }
}

const selectAllNodes = () => {
  selectedNodeIds.value = serviceNodes.value.map(n => n.id)
}

const clearSelectedNodes = () => {
  selectedNodeIds.value = []
}

watch(activeNodeId, async () => {
  loadActiveContent()
})

watch(content, (val) => {
  if (isProgrammaticUpdate.value) return
  const nid = activeNodeId.value
  if (!drafts[nid]) {
    drafts[nid] = { original: '', draft: val, hasPulled: false }
  } else {
    drafts[nid].draft = val
  }
})

const fetchBackups = async (nid: number) => {
  backups.value = await api.get(`/configs/backups/${nid}`)
}

const openBackupsDialog = async () => {
  if (!activeNodeId.value) return
  showBackupsDialog.value = true
  await fetchBackups(activeNodeId.value)
}

const fetchServiceNodes = async () => {
  if (!node.value?.service_id) return
  service.value = await api.get(`/services/${node.value.service_id}`)
  serviceNodes.value = service.value?.nodes || []
  serviceConfigType.value = (service.value?.config_type || 'yaml').toLowerCase() === 'json' ? 'json' : 'yaml'
  const ids = serviceNodes.value.map(n => n.id)
  if (!ids.length) return
  if (!ids.includes(activeNodeId.value)) activeNodeId.value = ids[0]
  // 尽量保留用户选中状态；首次进入时默认全选，方便“一键拉取”
  if (!selectedNodeIds.value.length) {
    selectedNodeIds.value = ids.slice()
  } else {
    selectedNodeIds.value = selectedNodeIds.value.filter(id => ids.includes(id))
  }
}

const fetchInitialData = async () => {
  node.value = await api.get(`/nodes/${nodeIdFromRoute.value}`)
  if (node.value?.service_id) await fetchServiceNodes()
  else serviceConfigType.value = 'yaml'
}

const pullNodes = async (nodeIds: number[], opts?: { silent?: boolean }) => {
  if (!nodeIds.length) return
  pulling.value = true
  try {
    const results: any = await api.post(
      '/configs/pull',
      { node_ids: nodeIds },
      { skipGlobalErrorMessage: true }
    )
    if (!Array.isArray(results)) {
      throw new Error('拉取接口返回数据格式异常（非数组），请检查服务端版本或代理配置')
    }
    let successCount = 0
    let failedCount = 0
    const failedPulls: Array<{ id: number; label: string; message: string }> = []
    const updatedActive = results.some((r: any) => r?.success && r?.node_id === activeNodeId.value)
    for (const r of results) {
      if (r?.success) {
        successCount++
        const nid = r.node_id as number
        drafts[nid] = {
          original: r.content ?? '',
          draft: r.content ?? '',
          hasPulled: true
        }
      } else {
        failedCount++
        const nid = r.node_id as number
        const label = r?.node_name || r?.ip_address ? `${r?.node_name || ''} ${r?.ip_address || ''}`.trim() : `节点 ${nid}`
        failedPulls.push({
          id: nid,
          label,
          message: r?.error || '拉取失败（未返回原因）'
        })
      }
    }

    if (updatedActive) loadActiveContent()
    if (!opts?.silent) {
      if (failedCount === 0) ElMessage.success(`拉取成功（${successCount}台）`)
      else {
        ElMessage.warning(`拉取完成：成功${successCount}台，失败${failedCount}台`)
        const preview = failedPulls
          .slice(0, 5)
          .map(f => `- ${f.label}（ID ${f.id}）: ${f.message}`)
          .join('\n')
        await ElMessageBox.alert(
          `失败明细（前5条）：\n${preview}${failedPulls.length > 5 ? `\n... 还有 ${failedPulls.length - 5} 条` : ''}`,
          '部分拉取失败',
          { type: 'warning' }
        )
      }
    }
  } catch (err) {
    const msg = formatApiError(err)
    if (!opts?.silent) await ElMessageBox.alert(msg, '拉取失败', { type: 'error' })
    else ElMessage.error(`拉取失败：${msg}`)
  } finally {
    pulling.value = false
  }
}

const pullConfig = async () => {
  await pullNodes([activeNodeId.value], { silent: false })
}

const pullSelected = async () => {
  await pullNodes(selectedNodeIds.value, { silent: false })
}

const validateContent = async () => {
  try {
    const result: any = await api.post(
      '/configs/validate',
      { content: content.value, config_type: serviceConfigType.value },
      { skipGlobalErrorMessage: true }
    )
    if (result.valid) ElMessage.success('配置语法正确')
    else (result.errors ?? []).forEach((e: string) => ElMessage.error(e))
  } catch (err) {
    await ElMessageBox.alert(formatApiError(err), '验证失败', { type: 'error' })
  }
}

const onPushDialogOpened = async () => {
  pushDiffLoading.value = true
  remoteContent.value = ''
  try {
    const res: any = await api.post(
      '/configs/diff',
      { node_ids: [activeNodeId.value] },
      { skipGlobalErrorMessage: true }
    )
    const item = res?.configs?.find((c: any) => c.node_id === activeNodeId.value)
    remoteContent.value = item?.content ?? '(无法获取远端内容或当前为空)'
  } catch (err) {
    remoteContent.value = `获取远端配置失败：\n${formatApiError(err)}`
  } finally {
    pushDiffLoading.value = false
  }
}

const pushConfig = async () => {
  pushing.value = true
  try {
    const res: any = await api.post(
      '/configs/push',
      { node_id: activeNodeId.value, content: content.value, ...pushForm },
      { skipGlobalErrorMessage: true }
    )
    if (res?.success === true) {
      if (res?.error) {
        await ElMessageBox.alert(res.error, '推送成功，但重启未生效', { type: 'warning' })
      } else {
        ElMessage.success('推送成功')
      }
      showPushDialog.value = false
      // 推送成功后，标记当前草稿为已同步
      if (drafts[activeNodeId.value]) {
        drafts[activeNodeId.value].original = content.value
        drafts[activeNodeId.value].hasPulled = true
      } else {
        drafts[activeNodeId.value] = { original: content.value, draft: content.value, hasPulled: true }
      }
      // 刷新节点信息，展示 `last_deploy_at`
      await fetchServiceNodes()
      loadActiveContent()
      if (showBackupsDialog.value) await fetchBackups(activeNodeId.value)
    } else {
      await ElMessageBox.alert(res?.error || '推送结果异常', '推送失败', { type: 'error' })
    }
  } catch (err: any) {
    await ElMessageBox.alert(formatApiError(err), '推送失败', { type: 'error' })
  } finally {
    pushing.value = false
  }
}

const pushSelected = async () => {
  const ids = selectedNodeIds.value.slice()
  if (!ids.length) return

  await ElMessageBox.confirm(
    `确定推送到选中的 ${ids.length} 台服务器实例？（将按各自草稿内容逐台推送）`,
    '确认批量推送',
    { type: 'warning', confirmButtonText: '开始推送', cancelButtonText: '取消' }
  )

  // 对没拉取过的节点先静默拉取一次（只针对“从未拉取”的节点，不覆盖已有草稿）
  const needPull = ids.filter(id => !drafts[id]?.hasPulled)
  if (needPull.length) {
    await pullNodes(needPull, { silent: true })
  }

  pushingSelected.value = true
  let ok = 0
  const failed: Array<{ id: number; message: string }> = []
  try {
    for (const id of ids) {
      const d = drafts[id]
      const payloadContent = (id === activeNodeId.value ? content.value : d?.draft) ?? ''
      if (!payloadContent) {
        failed.push({ id, message: '内容为空（未拉取或无草稿）' })
        continue
      }

      try {
        const res: any = await api.post(
          '/configs/push',
          { node_id: id, content: payloadContent, ...pushForm },
          { skipGlobalErrorMessage: true }
        )
        if (res?.success === true) {
          ok++
          if (drafts[id]) {
            drafts[id].draft = payloadContent
            drafts[id].original = payloadContent
            drafts[id].hasPulled = true
          } else {
            drafts[id] = { draft: payloadContent, original: payloadContent, hasPulled: true }
          }
        } else {
          failed.push({ id, message: res?.error || '推送结果异常' })
        }
      } catch (err: any) {
        failed.push({ id, message: formatApiError(err) })
      }
    }
  } finally {
    pushingSelected.value = false
  }

  await fetchServiceNodes()
  loadActiveContent()
  if (showBackupsDialog.value) await fetchBackups(activeNodeId.value)

  if (!failed.length) {
    ElMessage.success(`批量推送成功（${ok}台）`)
  } else {
    ElMessage.warning(`批量推送完成：成功${ok}台，失败${failed.length}台，详见弹窗中的失败原因`)
    // 同时弹一条更明确的失败摘要（只展示前几条，避免过长）
    const preview = failed
      .slice(0, 5)
      .map(f => `- 节点 ${f.id}: ${f.message}`)
      .join('\n')
    await ElMessageBox.alert(
      `失败明细（前5条）：\n${preview}${failed.length > 5 ? `\n... 还有 ${failed.length - 5} 条` : ''}`,
      '部分推送失败',
      { type: 'warning' }
    )
  }
}

const restoreBackup = async (backup: any) => {
  await ElMessageBox.confirm(`确定恢复到版本 ${backup.version}?`, '确认')
  try {
    await api.post('/configs/restore', { backup_id: backup.id }, { skipGlobalErrorMessage: true })
    ElMessage.success('恢复成功')
    showBackupsDialog.value = false
    // 恢复完成后静默拉取当前节点，避免弹重复的“拉取成功”
    await pullNodes([activeNodeId.value], { silent: true })
  } catch (err) {
    await ElMessageBox.alert(formatApiError(err), '恢复失败', { type: 'error' })
  }
}

onMounted(async () => {
  await fetchInitialData()
  await pullNodes([activeNodeId.value], { silent: true })
  loadActiveContent()
})
</script>

<style scoped>
.node-row {
  padding: 10px 10px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  background: #fff;
  margin-bottom: 10px;
  cursor: pointer;
  transition: all 0.12s ease;
}
.node-row:hover {
  border-color: #dcdfe6;
}
.node-row.active {
  border-color: #409eff;
  box-shadow: 0 0 0 1px rgba(64, 158, 255, 0.18) inset;
  background: #ecf5ff;
}
.push-diff-header { display: flex; gap: 0; margin-bottom: 8px; }
.push-diff-header .diff-label { flex: 1; padding: 6px 12px; font-size: 13px; font-weight: 500; }
.push-diff-header .diff-label.old { background: #fef0f0; color: #f56c6c; border-radius: 4px 4px 0 0; margin-right: 4px; }
.push-diff-header .diff-label.new { background: #f0f9eb; color: #67c23a; border-radius: 4px 4px 0 0; margin-left: 4px; }
.push-diff-editors { display: flex; gap: 8px; height: 420px; border: 1px solid #dcdfe6; border-radius: 4px; overflow: hidden; }
.push-diff-editors .diff-editor { flex: 1; min-width: 0; }
</style>
