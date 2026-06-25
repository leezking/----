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
          <el-button type="success" @click="showPushDialog=true" :disabled="!canPushActive">推送当前</el-button>
          <el-button
            type="success"
            plain
            @click="pushSelected"
            :loading="pushingSelected"
            :disabled="!selectedNodeIds.length"
          >
            推送选中
          </el-button>
          <el-button type="warning" plain @click="openRestartDialog('current')" :disabled="!activeNodeId">
            重启当前
          </el-button>
          <el-button
            type="warning"
            plain
            @click="openRestartDialog('selected')"
            :loading="restarting"
            :disabled="!selectedNodeIds.length"
          >
            重启选中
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
                <el-tag v-if="pullErrors[n.id]" size="small" type="danger">拉取失败</el-tag>
                <el-tag v-else-if="drafts[n.id]?.hasPulled" size="small" type="success">已拉取</el-tag>
                <el-tag v-else size="small" type="info">未拉取</el-tag>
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
        <el-alert
          v-if="activePullError"
          :title="activePullError"
          type="error"
          show-icon
          :closable="false"
        />
        <el-alert
          v-else-if="activeDraft?.hasPulled && content === ''"
          title="当前远端配置文件内容为空"
          type="info"
          show-icon
          :closable="false"
        />
        <el-alert
          v-else-if="!activeDraft?.hasPulled"
          title="当前节点尚未拉取配置，请点击“拉取当前”或“拉取选中”"
          type="warning"
          show-icon
          :closable="false"
        />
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
        </el-form>
      </template>
      <template #footer>
        <el-button @click="showPushDialog=false">取消</el-button>
        <el-button type="primary" @click="pushConfig" :loading="pushing">确定推送</el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="showRestartDialog"
      title="重启服务"
      width="560px"
      :close-on-click-modal="false"
    >
      <el-alert
        title="重启操作独立于配置推送，只会执行下面填写的远程命令。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom:16px"
      />
      <el-form :model="restartForm" label-width="90px">
        <el-form-item label="目标节点">
          <span>{{ restartTargetSummary }}</span>
        </el-form-item>
        <el-form-item label="重启命令" required>
          <el-input
            v-model="restartForm.command"
            placeholder="如: systemctl restart nginx"
            clearable
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showRestartDialog=false">取消</el-button>
        <el-button type="warning" :loading="restarting" :disabled="!restartForm.command.trim()" @click="restartNodes">确认重启</el-button>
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
const restarting = ref(false)
const showBackupsDialog = ref(false), showPreviewDialog = ref(false), showPushDialog = ref(false)
const showRestartDialog = ref(false)
const previewContent = ref('')
const remoteContent = ref('')
const pushDiffLoading = ref(false)
const pushForm = reactive({ remark: '' })
const restartForm = reactive({ command: '' })
const restartTargetMode = ref<'current' | 'selected'>('current')
const language = computed(() => (serviceConfigType.value === 'yaml' ? 'yaml' : 'json'))
const editorOptions = { minimap: { enabled: false }, fontSize: 14, lineNumbers: 'on' as const, scrollBeyondLastLine: false, automaticLayout: true, tabSize: 2 }

type DraftState = { original: string; draft: string; hasPulled: boolean }
const drafts = reactive<Record<number, DraftState>>({})
const pullErrors = reactive<Record<number, string>>({})
const isProgrammaticUpdate = ref(false)

const activeNode = computed(() => {
  return serviceNodes.value.find(n => n.id === activeNodeId.value) || node.value
})

const activeDraft = computed(() => drafts[activeNodeId.value])
const activePullError = computed(() => pullErrors[activeNodeId.value] || '')
const canPushActive = computed(() => !!activeNodeId.value && !!activeDraft.value?.hasPulled && !activePullError.value)

const activeConfigPath = computed(() => {
  return activeNode.value?.config_path || service.value?.default_config_path || ''
})

const restartTargetIds = computed(() => {
  if (restartTargetMode.value === 'current') return activeNodeId.value ? [activeNodeId.value] : []
  return selectedNodeIds.value.slice()
})

const restartTargetSummary = computed(() => {
  const ids = restartTargetIds.value
  if (!ids.length) return '未选择节点'
  if (ids.length === 1) {
    const n = serviceNodes.value.find(item => item.id === ids[0]) || activeNode.value
    return n ? `${n.name || n.ip_address || '节点'}（ID ${ids[0]}）` : `节点 ${ids[0]}`
  }
  return `${ids.length} 台节点`
})

const escapeHtml = (value: any) => String(value ?? '')
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;')
  .replace(/'/g, '&#39;')

const requireDangerConfirm = async (title: string, lines: string[]) => {
  const message = [
    '<div style="padding:10px 12px;border:1px solid #f56c6c;background:#fef0f0;color:#b42318;border-radius:4px;line-height:1.7;">',
    '<div style="font-weight:700;font-size:15px;margin-bottom:6px;">高危操作，请务必确认</div>',
    ...lines.map(line => `<div>${escapeHtml(line)}</div>`),
    '<div style="margin-top:8px;font-weight:700;">继续执行前，请在下方输入“确认”。</div>',
    '</div>'
  ].join('')
  try {
    await ElMessageBox.prompt(message, title, {
      type: 'error',
      dangerouslyUseHTMLString: true,
      confirmButtonText: '确认执行',
      cancelButtonText: '取消',
      inputPlaceholder: '请输入：确认',
      inputPattern: /^确认$/,
      inputErrorMessage: '必须输入“确认”才可继续',
      closeOnClickModal: false,
      closeOnPressEscape: false,
      distinguishCancelAndClose: true
    })
    return true
  } catch {
    return false
  }
}

const nodeLabelById = (id: number) => {
  const n = serviceNodes.value.find(item => item.id === id)
  if (!n) return `节点 ${id}`
  return `${n.name || n.ip_address || '节点'}（${n.ip_address || `ID ${id}`}）`
}

const formatDateTime = (v: any) => {
  if (!v) return '-'
  try { return new Date(v).toLocaleString() } catch { return '-' }
}

const isNodeDirty = (nid: number) => {
  const d = drafts[nid]
  return !!d?.hasPulled && d.draft !== d.original
}

const loadNodeContent = (nid: number) => {
  const d = drafts[nid]
  isProgrammaticUpdate.value = true
  content.value = d?.draft ?? ''
  isProgrammaticUpdate.value = false
}

const loadActiveContent = () => {
  loadNodeContent(activeNodeId.value)
}

const setActiveNode = async (nid: number) => {
  if (!nid) return
  activeNodeId.value = nid
  const d = drafts[nid]
  // 未拉取过的节点：切换后自动静默拉取，减少“点开-拉取”的来回操作
  if (!d || !d.hasPulled) {
    await pullNodes([nid], { silent: true, focusNodeId: nid })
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
  try {
    service.value = await api.get(`/services/${node.value.service_id}`)
  } catch (err) {
    service.value = null
    serviceNodes.value = node.value ? [node.value] : []
    selectedNodeIds.value = activeNodeId.value ? [activeNodeId.value] : []
    ElMessage.warning(`服务节点列表加载失败，已仅显示当前节点：${formatApiError(err)}`)
    return
  }
  const nodes = Array.isArray(service.value?.nodes) ? service.value.nodes.slice() : []
  if (node.value && !nodes.some((n: any) => n.id === node.value.id)) {
    nodes.unshift(node.value)
  }
  serviceNodes.value = nodes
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
  else {
    serviceNodes.value = node.value ? [node.value] : []
    serviceConfigType.value = 'yaml'
  }
}

const pullNodes = async (nodeIds: number[], opts?: { silent?: boolean; focusNodeId?: number }) => {
  if (!nodeIds.length) return
  const focusNodeId = opts?.focusNodeId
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
    let shouldReloadNodeId: number | null = null
    for (const r of results) {
      if (r?.success) {
        successCount++
        const nid = r.node_id as number
        drafts[nid] = {
          original: r.content ?? '',
          draft: r.content ?? '',
          hasPulled: true
        }
        delete pullErrors[nid]
        if (nid === focusNodeId || (!focusNodeId && nid === activeNodeId.value)) {
          shouldReloadNodeId = nid
        }
      } else {
        failedCount++
        const nid = r.node_id as number
        const label = r?.node_name || r?.ip_address ? `${r?.node_name || ''} ${r?.ip_address || ''}`.trim() : `节点 ${nid}`
        pullErrors[nid] = r?.error || '拉取失败（未返回原因）'
        failedPulls.push({
          id: nid,
          label,
          message: pullErrors[nid]
        })
        if ((nid === focusNodeId || (!focusNodeId && nid === activeNodeId.value)) && !drafts[nid]?.hasPulled) {
          shouldReloadNodeId = nid
        }
      }
    }

    if (shouldReloadNodeId !== null) {
      activeNodeId.value = shouldReloadNodeId
      loadNodeContent(shouldReloadNodeId)
    }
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
  const targetId = activeNodeId.value
  await pullNodes([targetId], { silent: false, focusNodeId: targetId })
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
  if (!activeDraft.value?.hasPulled) {
    await ElMessageBox.alert('当前节点尚未成功拉取配置，禁止直接推送。请先点击“拉取当前”，确认编辑器内容无误后再推送。', '禁止推送', { type: 'error' })
    return
  }
  if (activePullError.value) {
    await ElMessageBox.alert(`当前节点最近一次拉取失败，禁止推送。\n${activePullError.value}`, '禁止推送', { type: 'error' })
    return
  }
  const confirmed = await requireDangerConfirm('高危操作：推送线上配置', [
    `目标节点：${nodeLabelById(activeNodeId.value)}`,
    `配置路径：${activeConfigPath.value || '未配置'}`,
    '该操作会覆盖远端配置文件。系统会在推送前备份，但仍可能影响线上服务。',
    '请确认已完成内容对比、语法校验，并确认当前编辑器内容就是要发布的配置。'
  ])
  if (!confirmed) return

  pushing.value = true
  try {
    const res: any = await api.post(
      '/configs/push',
      { node_id: activeNodeId.value, content: content.value, remark: pushForm.remark },
      { skipGlobalErrorMessage: true }
    )
    if (res?.success === true) {
      if (res?.error) {
        await ElMessageBox.alert(res.error, '推送成功，但存在提示', { type: 'warning' })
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

  const notPulled = ids.filter(id => !drafts[id]?.hasPulled)
  const failedPull = ids.filter(id => pullErrors[id])
  if (notPulled.length || failedPull.length) {
    const details = [
      ...notPulled.map(id => `- ${nodeLabelById(id)}：尚未拉取`),
      ...failedPull.map(id => `- ${nodeLabelById(id)}：${pullErrors[id]}`)
    ].slice(0, 10).join('\n')
    await ElMessageBox.alert(
      `选中节点中存在未成功拉取的配置，禁止批量推送。\n请先拉取并确认内容后再推送。\n\n${details}`,
      '禁止批量推送',
      { type: 'error' }
    )
    return
  }

  const confirmed = await requireDangerConfirm('高危操作：批量推送线上配置', [
    `目标节点：${ids.length} 台`,
    `节点列表：${ids.map(id => nodeLabelById(id)).join('、')}`,
    '该操作会逐台覆盖远端配置文件。系统会在推送前备份，但仍可能影响线上服务。',
    '请确认每台节点都已拉取成功，并确认各自草稿内容无误。'
  ])
  if (!confirmed) return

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
          { node_id: id, content: payloadContent, remark: pushForm.remark },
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

const openRestartDialog = (mode: 'current' | 'selected') => {
  restartTargetMode.value = mode
  showRestartDialog.value = true
}

const restartNodes = async () => {
  const ids = restartTargetIds.value
  const command = restartForm.command.trim()
  if (!ids.length) {
    ElMessage.warning('请选择需要重启的节点')
    return
  }
  if (!command) {
    ElMessage.warning('请填写重启命令')
    return
  }

  const confirmed = await requireDangerConfirm('高危操作：重启线上服务', [
    `目标节点：${restartTargetSummary.value}`,
    `重启命令：${command}`,
    '该操作会在远端服务器执行命令，可能导致服务短暂不可用或重启失败。',
    '请确认命令无误，并确认当前时间窗口允许执行重启。'
  ])
  if (!confirmed) return

  restarting.value = true
  try {
    const results: any = await api.post(
      '/configs/restart',
      { node_ids: ids, command },
      { skipGlobalErrorMessage: true }
    )
    if (!Array.isArray(results)) {
      throw new Error('重启接口返回数据格式异常（非数组）')
    }

    const successCount = results.filter((r: any) => r?.success).length
    const failed = results.filter((r: any) => !r?.success)
    if (!failed.length) {
      ElMessage.success(`重启命令已执行成功（${successCount}台）`)
      showRestartDialog.value = false
      return
    }

    ElMessage.warning(`重启完成：成功${successCount}台，失败${failed.length}台`)
    const preview = failed
      .slice(0, 5)
      .map((f: any) => `- ${f.node_name || f.ip_address || `节点 ${f.node_id}`}: ${f.error || '执行失败'}`)
      .join('\n')
    await ElMessageBox.alert(
      `失败明细（前5条）：\n${preview}${failed.length > 5 ? `\n... 还有 ${failed.length - 5} 条` : ''}`,
      '部分重启失败',
      { type: 'warning' }
    )
  } catch (err) {
    await ElMessageBox.alert(formatApiError(err), '重启失败', { type: 'error' })
  } finally {
    restarting.value = false
  }
}

const restoreBackup = async (backup: any) => {
  const confirmed = await requireDangerConfirm('高危操作：恢复线上配置', [
    `目标节点：${nodeLabelById(backup.node_id)}`,
    `恢复版本：${backup.version}`,
    `配置路径：${backup.config_path || activeConfigPath.value || '未配置'}`,
    '该操作会把远端配置覆盖为历史版本，可能影响线上服务。',
    '请确认选择的历史版本正确，并确认恢复后是否需要单独执行重启。'
  ])
  if (!confirmed) return
  try {
    await api.post('/configs/restore', { backup_id: backup.id }, { skipGlobalErrorMessage: true })
    ElMessage.success('恢复成功')
    showBackupsDialog.value = false
    // 恢复完成后静默拉取当前节点，避免弹重复的“拉取成功”
    const targetId = activeNodeId.value
    await pullNodes([targetId], { silent: true, focusNodeId: targetId })
  } catch (err) {
    await ElMessageBox.alert(formatApiError(err), '恢复失败', { type: 'error' })
  }
}

onMounted(async () => {
  await fetchInitialData()
  const targetId = activeNodeId.value
  await pullNodes([targetId], { silent: true, focusNodeId: targetId })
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
