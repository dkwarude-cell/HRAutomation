import axios from 'axios'

/** Backend base URL. Cleaned defensively: an invisible byte-order mark or stray whitespace in the
 * build-time setting would otherwise turn every request into a relative URL on the frontend host. */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1')
  .replace(/^[\uFEFF\s]+|[\s/]+$/g, '')

/** WebSocket URL for a backend path (http -> ws, https -> wss). */
export function wsUrl(path: string): string {
  return API_URL.replace(/^http/, 'ws') + path
}

const api = axios.create({ baseURL: API_URL })

api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('aria_token')
    if (token) config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      if (typeof window !== 'undefined') {
        const alreadyOnLogin = window.location.pathname === '/login'
        if (!alreadyOnLogin) {
          localStorage.removeItem('aria_token')
          localStorage.removeItem('aria_user')
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(err)
  }
)

export default api
