<template>
  <div class="dashboard">
    <el-row :gutter="20" style="margin-bottom:20px">
      <el-col :span="6"><el-card><div style="display:flex;align-items:center"><div style="width:56px;height:56px;border-radius:8px;background:#409eff;display:flex;align-items:center;justify-content:center;color:#fff;margin-right:16px"><el-icon :size="28"><Grid /></el-icon></div><div><div style="font-size:28px;font-weight:600">{{ dashboard?.total_services || 0 }}</div><div style="color:#909399">服务总数</div></div></div></el-card></el-col>
      <el-col :span="6"><el-card><div style="display:flex;align-items:center"><div style="width:56px;height:56px;border-radius:8px;background:#67c23a;display:flex;align-items:center;justify-content:center;color:#fff;margin-right:16px"><el-icon :size="28"><Monitor /></el-icon></div><div><div style="font-size:28px;font-weight:600">{{ dashboard?.total_nodes || 0 }}</div><div style="color:#909399">节点总数</div></div></div></el-card></el-col>
      <el-col :span="6"><el-card><div style="display:flex;align-items:center"><div style="width:56px;height:56px;border-radius:8px;background:#67c23a;display:flex;align-items:center;justify-content:center;color:#fff;margin-right:16px"><el-icon :size="28"><CircleCheck /></el-icon></div><div><div style="font-size:28px;font-weight:600;color:#67c23a">{{ dashboard?.online_nodes || 0 }}</div><div style="color:#909399">在线节点</div></div></div></el-card></el-col>
      <el-col :span="6"><el-card><div style="display:flex;align-items:center"><div style="width:56px;height:56px;border-radius:8px;background:#f56c6c;display:flex;align-items:center;justify-content:center;color:#fff;margin-right:16px"><el-icon :size="28"><CircleClose /></el-icon></div><div><div style="font-size:28px;font-weight:600;color:#f56c6c">{{ dashboard?.offline_nodes || 0 }}</div><div style="color:#909399">离线节点</div></div></div></el-card></el-col>
    </el-row>
    <el-card>
      <template #header><div style="display:flex;justify-content:space-between;align-items:center"><span>服务状态</span><el-button type="primary" @click="refreshStatus" :loading="loading"><el-icon><Refresh /></el-icon>刷新状态</el-button></div></template>
      <div v-for="service in dashboard?.services" :key="service.service_id" style="padding:16px;border-bottom:1px solid #ebeef5">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <span style="font-size:16px;font-weight:500">
            {{ service.group_name ? service.group_name + '：' : '' }}{{ service.service_name }}
          </span>
          <el-tag :type="service.offline_nodes === 0 ? 'success' : service.online_nodes === 0 ? 'danger' : 'warning'">
            {{ service.online_nodes }}/{{ service.total_nodes }} 在线
          </el-tag>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:12px">
          <div v-for="node in service.nodes" :key="node.node_id" @click="$router.push(`/config/${node.node_id}`)" style="cursor:pointer;padding:8px 12px;background:#f5f7fa;border-radius:6px;display:flex;align-items:center;gap:8px">
            <span :style="{width:'8px',height:'8px',borderRadius:'50%',background:node.status==='online'?'#67c23a':node.status==='offline'?'#f56c6c':'#909399'}"></span>
            <span style="font-family:monospace">{{ node.ip_address }}</span>
            <span v-if="node.response_time" style="font-size:12px;color:#909399">{{ node.response_time.toFixed(1) }}ms</span>
          </div>
        </div>
      </div>
      <el-empty v-if="!dashboard?.services?.length" description="暂无服务数据" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const dashboard = ref<any>(null)
const loading = ref(false)

const fetchDashboard = async () => {
  loading.value = true
  try { dashboard.value = await api.get('/monitor/dashboard') }
  catch { ElMessage.error('获取监控数据失败') }
  finally { loading.value = false }
}

const refreshStatus = async () => {
  loading.value = true
  try { await api.post('/monitor/refresh'); await fetchDashboard(); ElMessage.success('刷新完成') }
  catch { ElMessage.error('刷新失败') }
  finally { loading.value = false }
}

onMounted(fetchDashboard)
</script>
