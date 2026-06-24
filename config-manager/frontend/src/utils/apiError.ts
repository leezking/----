import axios, { type AxiosError } from 'axios'

/** 将 Axios / 后端错误转为可读说明（含 FastAPI 422 的 detail 数组） */
export function formatApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const ax = error as AxiosError<Record<string, unknown>>
    const raw = ax.response?.data
    if (typeof raw === 'string' && raw.trim()) {
      const s = raw.trim()
      return s.length > 2000 ? `${s.slice(0, 2000)}…` : s
    }
    const data = raw
    if (data && typeof data === 'object') {
      const detail = data.detail
      if (typeof detail === 'string' && detail.trim()) return detail.trim()
      if (Array.isArray(detail)) {
        const lines = detail.map((item: unknown) => {
          if (typeof item === 'string') return item
          if (item && typeof item === 'object' && 'msg' in item) {
            const o = item as { msg?: string; loc?: unknown[] }
            const loc = Array.isArray(o.loc) ? o.loc.filter((x) => x !== 'body').join('.') : ''
            const msg = o.msg != null ? String(o.msg) : ''
            return loc ? `${loc}: ${msg}` : msg
          }
          try {
            return JSON.stringify(item)
          } catch {
            return String(item)
          }
        })
        return lines.filter(Boolean).join('\n') || '请求参数校验失败'
      }
      if (detail != null && typeof detail === 'object') {
        try {
          return JSON.stringify(detail)
        } catch {
          return String(detail)
        }
      }
      const msg = data.message
      if (typeof msg === 'string' && msg.trim()) return msg.trim()
    }
    const status = ax.response?.status
    if (status != null) {
      const text = ax.response?.statusText || ''
      if (data && typeof data === 'object' && Object.keys(data).length) {
        try {
          return `HTTP ${status}${text ? ` ${text}` : ''}\n${JSON.stringify(data)}`
        } catch {
          return `HTTP ${status}${text ? ` ${text}` : ''}`
        }
      }
      return `HTTP ${status}${text ? ` ${text}` : ''}`
    }
    if (ax.code === 'ECONNABORTED') return '请求超时，请稍后重试'
    if (typeof ax.message === 'string' && ax.message) return ax.message
  }
  if (error instanceof Error) return error.message
  if (typeof error === 'string') return error
  return '未知错误'
}
