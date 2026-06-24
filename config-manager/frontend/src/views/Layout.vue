<template>
  <el-container class="layout-container">
    <el-aside width="220px" class="layout-aside">
      <div class="logo"><h1>配置管理</h1></div>
      <el-menu :default-active="route.path" router background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF">
        <el-menu-item index="/dashboard"><el-icon><Monitor /></el-icon><span>监控大屏</span></el-menu-item>
        <el-menu-item index="/servers"><el-icon><Monitor /></el-icon><span>服务器管理</span></el-menu-item>
        <el-menu-item index="/services"><el-icon><Grid /></el-icon><span>服务管理</span></el-menu-item>
        <el-menu-item index="/credentials"><el-icon><Key /></el-icon><span>凭证管理</span></el-menu-item>
        <el-menu-item index="/users" v-if="userStore.user?.is_superuser"><el-icon><User /></el-icon><span>用户管理</span></el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header class="layout-header">
        <el-dropdown @command="handleCommand">
          <span class="user-dropdown">
            <el-avatar :size="32" icon="User" />
            <span class="current-user">当前用户：{{ currentUserName }}</span>
            <el-tag v-if="userStore.user?.role" size="small" type="info">{{ roleLabel(userStore.user.role) }}</el-tag>
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="changePassword">修改密码</el-dropdown-item>
              <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </el-header>
      <el-main class="layout-main"><router-view /></el-main>
    </el-container>

    <el-dialog v-model="showPasswordDialog" title="修改密码" width="400px" @closed="passwordForm.old_password=''; passwordForm.new_password=''; passwordForm.confirm=''">
      <el-form :model="passwordForm" label-width="90px">
        <el-form-item label="原密码" required>
          <el-input v-model="passwordForm.old_password" type="password" placeholder="请输入当前密码" show-password />
        </el-form-item>
        <el-form-item label="新密码" required>
          <el-input v-model="passwordForm.new_password" type="password" placeholder="至少 6 位" show-password />
        </el-form-item>
        <el-form-item label="确认新密码" required>
          <el-input v-model="passwordForm.confirm" type="password" placeholder="再次输入新密码" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showPasswordDialog=false">取消</el-button>
        <el-button type="primary" :loading="passwordSubmitting" @click="submitChangePassword">确定</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, reactive } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const showPasswordDialog = ref(false)
const passwordSubmitting = ref(false)
const passwordForm = reactive({ old_password: '', new_password: '', confirm: '' })

const roleLabel = (role: string) => ({
  readonly: '只读',
  editor: '可修改',
  admin: '管理员',
  user: '可修改',
  viewer: '只读'
}[role] || role)

const currentUserName = computed(() => userStore.user?.username || '加载中')

onMounted(async () => {
  if (userStore.token && !userStore.user) {
    try {
      await userStore.fetchUser()
    } catch {
      userStore.logout()
      router.push('/login')
    }
  }
})

const handleCommand = (command: string) => {
  if (command === 'logout') {
    userStore.logout()
    router.push('/login')
  } else if (command === 'changePassword') {
    showPasswordDialog.value = true
  }
}

const submitChangePassword = async () => {
  if (!passwordForm.old_password) {
    ElMessage.warning('请输入原密码')
    return
  }
  if (!passwordForm.new_password || passwordForm.new_password.length < 6) {
    ElMessage.warning('新密码至少 6 位')
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  passwordSubmitting.value = true
  try {
    await api.post('/auth/change-password', {
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password
    })
    ElMessage.success('密码已修改，请使用新密码登录')
    showPasswordDialog.value = false
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || '修改失败')
  } finally {
    passwordSubmitting.value = false
  }
}
</script>

<style scoped>
.layout-container { min-height: 100vh; }
.layout-aside { background-color: #304156; }
.logo { height: 60px; display: flex; align-items: center; justify-content: center; background-color: #263445; }
.logo h1 { color: #fff; font-size: 18px; margin: 0; }
.layout-header { background: #fff; box-shadow: 0 1px 4px rgba(0,21,41,.08); display: flex; justify-content: flex-end; align-items: center; }
.user-dropdown { display: flex; align-items: center; cursor: pointer; gap: 8px; }
.current-user { margin-left: 4px; }
.layout-main { background-color: #f0f2f5; padding: 20px; }
</style>
