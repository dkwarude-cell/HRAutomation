import axios from 'axios'

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1',
})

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
