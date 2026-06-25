'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Zap, Eye, EyeOff, AlertCircle } from 'lucide-react'
import api from '@/lib/api'
import { setToken, setCurrentUser } from '@/lib/auth'

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/login', { email, password })
      setToken(res.data.access_token)
      setCurrentUser(res.data.user)
      router.push('/dashboard')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  const fillDemo = () => {
    setEmail('demo@techcorp.io')
    setPassword('demo1234')
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex items-center justify-center gap-3 mb-4">
            <div className="w-12 h-12 rounded-xl bg-purple-600 flex items-center justify-center shadow-purple-lg">
              <Zap className="w-6 h-6 text-white" />
            </div>
          </div>
          <h1 className="text-3xl font-bold text-text-primary tracking-tight">ARIA</h1>
          <p className="text-text-muted mt-1">Recruitment Intelligence Platform</p>
        </div>

        <div className="bg-card border border-border rounded-2xl p-8 shadow-elevated">
          <h2 className="text-text-primary font-semibold text-lg mb-6">Login to ARIA</h2>

          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-text-secondary text-sm mb-1.5">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.io"
                required
                className="w-full bg-elevated border border-border rounded-lg px-4 py-2.5 text-text-primary placeholder:text-text-muted text-sm focus:outline-none focus:border-purple-600 transition-colors"
              />
            </div>
            <div>
              <label className="block text-text-secondary text-sm mb-1.5">Password</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  required
                  className="w-full bg-elevated border border-border rounded-lg px-4 py-2.5 pr-10 text-text-primary placeholder:text-text-muted text-sm focus:outline-none focus:border-purple-600 transition-colors"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-secondary"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {error && (
              <div className="flex items-center gap-2 text-red-400 bg-red-400/10 border border-red-400/20 rounded-lg px-3 py-2.5 text-sm">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-purple-600 hover:bg-purple-700 disabled:opacity-60 text-white font-semibold py-2.5 rounded-lg transition-colors text-sm"
            >
              {loading ? 'Logging in...' : 'Login to ARIA'}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-border">
            <p className="text-text-muted text-xs mb-3">Demo credentials:</p>
            <button
              onClick={fillDemo}
              className="w-full bg-elevated border border-border hover:border-purple-600/50 rounded-lg px-4 py-3 text-left transition-colors group"
            >
              <p className="text-text-secondary text-xs font-mono group-hover:text-text-primary transition-colors">
                demo@techcorp.io / demo1234
              </p>
              <p className="text-text-muted text-[10px] mt-0.5">Click to fill automatically</p>
            </button>
          </div>
        </div>

        <p className="text-center text-text-muted text-xs mt-6">
          ARIA Recruitment Intelligence — Powered by multi-agent AI
        </p>
      </div>
    </div>
  )
}
