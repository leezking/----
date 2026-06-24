import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import router from '@/router'
import { formatApiError } from '@/utils/apiError'

const api = axios.create({ baseURL: '/api/v1', timeout: 30000 })

api.interceptors.request.use((config) => {
  const userStore = useUserStore()
  if (userStore.token) config.headers.Authorization = `Bearer ${userStore.token}`
  return config
})

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const skip = error.config?.skipGlobalErrorMessage === true
    if (error.response) {
      const { status } = error.response
      if (status === 401) {
        const userStore = useUserStore()
        userStore.logout()
        router.push('/login')
        ElMessage.error('登录已过期')
      } else if (!skip) {
        ElMessage.error(formatApiError(error))
      }
    } else if (!skip) {
      ElMessage.error(formatApiError(error))
    }
    return Promise.reject(error)
  }
)

export default api
