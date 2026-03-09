import { defineStore } from 'pinia'
import api from '@/api'

interface UserState { token: string | null; user: any | null }

export const useUserStore = defineStore('user', {
  state: (): UserState => ({ token: localStorage.getItem('token'), user: null }),
  actions: {
    async login(username: string, password: string) {
      const res: any = await api.post('/auth/login', { username, password })
      this.token = res.access_token
      localStorage.setItem('token', res.access_token)
      await this.fetchUser()
    },
    async fetchUser() {
      if (!this.token) return
      this.user = await api.get('/auth/me')
    },
    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('token')
    }
  }
})
