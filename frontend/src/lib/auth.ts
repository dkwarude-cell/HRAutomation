export interface UserData {
  id: string
  email: string
  full_name: string
  company?: string
  role: string
  is_active: boolean
  created_at: string
}

export function getToken(): string | null {
  if (typeof window === 'undefined') return null
  return localStorage.getItem('aria_token')
}

export function setToken(token: string): void {
  if (typeof window === 'undefined') return
  localStorage.setItem('aria_token', token)
}

export function removeToken(): void {
  if (typeof window === 'undefined') return
  localStorage.removeItem('aria_token')
  localStorage.removeItem('aria_user')
}

export function isAuthenticated(): boolean {
  return !!getToken()
}

export function getCurrentUser(): UserData | null {
  if (typeof window === 'undefined') return null
  const raw = localStorage.getItem('aria_user')
  if (!raw) return null
  try {
    return JSON.parse(raw) as UserData
  } catch {
    return null
  }
}

export function setCurrentUser(user: UserData): void {
  if (typeof window === 'undefined') return
  localStorage.setItem('aria_user', JSON.stringify(user))
}
