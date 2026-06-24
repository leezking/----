import 'axios'

declare module 'axios' {
  interface AxiosRequestConfig {
    /** 为 true 时不走全局 ElMessage，由调用方展示完整原因（如 MessageBox） */
    skipGlobalErrorMessage?: boolean
  }
}
