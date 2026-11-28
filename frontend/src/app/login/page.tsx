'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { AlertCircle, Brain, Eye, EyeOff, MessageCircle, Moon, Radio, ShieldCheck, Sun, TrendingUp } from 'lucide-react'
import api from '@/lib/api'
import { setCurrentUser, setToken } from '@/lib/auth'
import { useTheme } from '@/lib/theme'
import { AriaMark } from '@/components/layout/Sidebar'
import { Button, Field, Input } from '@/components/ui/kit'

const FEATURES = [
  { icon: Radio, title: 'Scout', body: 'Matches every CV in your pool to each role by meaning, not just keywords.', tone: 'text-info bg-info/15' },
  { icon: Brain, title: 'Evaluator', body: 'Scores candidates on five dimensions and learns from your rejections.', tone: 'text-brand-soft bg-brand/15' },
  { icon: MessageCircle, title: 'Engager', body: 'Drafts a personal message for every candidate you approve.', tone: 'text-success bg-success/15' },
  { icon: TrendingUp, title: 'Predictor', body: 'Forecasts your next hires from your own hiring history.', tone: 'text-danger bg-danger/15' },
]

export default function LoginPage() {
  const router = useRouter()
  const { isDark, toggle } = useTheme()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [company, setCompany] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const isRegister = mode === 'register'

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (isRegister && password.length < 8) return setError('Password must be at least 8 characters')
    setLoading(true)
    try {
      const res = isRegister
        ? await api.post('/auth/register', { email, password, full_name: fullName, company: company || null })
        : await api.post('/auth/login', { email, password })
      setToken(res.data.access_token)
      setCurrentUser(res.data.user)
      router.push('/dashboard')
    } catch (err: unknown) {
      const r = (err as { response?: { status?: number; data?: { detail?: unknown } } }).response
      const detail = r?.data?.detail
      setError(typeof detail === 'string' ? detail
        : r?.status === 429 ? 'Too many attempts. Please wait a minute and try again.'
          : isRegister ? 'Could not create the account. Check your details.' : 'Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen bg-background">
      <aside className="relative hidden w-[46%] flex-col justify-between overflow-hidden border-r border-border bg-sidebar p-12 lg:flex">
        <div className="pointer-events-none absolute -left-32 -top-32 h-96 w-96 rounded-full bg-brand/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 right-0 h-96 w-96 rounded-full bg-info/10 blur-3xl" />
        <div className="relative flex items-center gap-3">
          <AriaMark size={40} />
          <div>
            <p className="font-display text-lg font-bold leading-none text-text-primary">ARIA</p>
            <p className="mt-1 text-[10px] uppercase tracking-[0.14em] text-text-muted">by DW SYSTEMS</p>
          </div>
        </div>
        <div className="relative max-w-md">
          <h1 className="font-display text-[34px] font-bold leading-tight text-text-primary">
            Four AI agents that find, evaluate and engage candidates <span className="text-brand-soft">so you can focus on people.</span>
          </h1>
          <div className="mt-10 space-y-5">
            {FEATURES.map((f) => (
              <div key={f.title} className="flex gap-4">
                <div className={`flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl ${f.tone}`}><f.icon className="h-5 w-5" /></div>
                <div><p className="text-sm font-semibold text-text-primary">{f.title}</p><p className="mt-0.5 text-[13px] leading-relaxed text-text-secondary">{f.body}</p></div>
              </div>
            ))}
          </div>
        </div>
        <p className="relative flex items-center gap-2 text-xs text-text-muted"><ShieldCheck className="h-4 w-4" /> You approve every candidate and every message. Nothing is sent without you.</p>
      </aside>

      <main className="relative flex flex-1 items-center justify-center p-6">
        <button onClick={toggle} aria-label="Toggle theme" className="absolute right-6 top-6 flex h-9 w-9 items-center justify-center rounded-lg border border-border text-text-secondary hover:bg-elevated">
          {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
        <div className="w-full max-w-[400px] animate-fade-in">
          <div className="mb-8 flex items-center gap-3 lg:hidden">
            <AriaMark size={36} />
            <div><p className="font-display font-bold text-text-primary">ARIA</p><p className="text-[10px] uppercase tracking-[0.14em] text-text-muted">by DW SYSTEMS</p></div>
          </div>
          <h2 className="text-2xl font-semibold text-text-primary">{isRegister ? 'Create your account' : 'Welcome back'}</h2>
          <p className="mt-1.5 text-[13px] text-text-secondary">{isRegister ? 'Start hiring with ARIA in a couple of minutes.' : 'Sign in to your ARIA workspace.'}</p>

          <form onSubmit={submit} className="mt-8 space-y-4">
            {isRegister && <>
              <Field label="Full name"><Input required value={fullName} onChange={(e) => setFullName(e.target.value)} autoComplete="name" /></Field>
              <Field label="Company" hint="Optional. Used to sign your outreach."><Input value={company} onChange={(e) => setCompany(e.target.value)} autoComplete="organization" /></Field>
            </>}
            <Field label="Email"><Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@company.com" autoComplete="email" /></Field>
            <Field label="Password">
              <div className="relative">
                <Input type={showPassword ? 'text' : 'password'} required value={password} onChange={(e) => setPassword(e.target.value)}
                  placeholder={isRegister ? 'At least 8 characters' : '••••••••'} autoComplete={isRegister ? 'new-password' : 'current-password'} className="pr-10" />
                <button type="button" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text-secondary">
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </Field>
            {error && (
              <div className="flex items-center gap-2 rounded-lg border border-critical/25 bg-critical/10 px-3 py-2.5 text-[13px] text-critical">
                <AlertCircle className="h-4 w-4 flex-shrink-0" />{error}
              </div>
            )}
            <Button type="submit" loading={loading} className="w-full py-2.5">{isRegister ? 'Create account' : 'Sign in'}</Button>
          </form>

          <p className="mt-6 text-center text-[13px] text-text-secondary">
            {isRegister ? 'Already have an account?' : 'New to ARIA?'}{' '}
            <button type="button" onClick={() => { setMode(isRegister ? 'login' : 'register'); setError('') }} className="font-semibold text-brand-soft hover:underline">
              {isRegister ? 'Sign in' : 'Create an account'}
            </button>
          </p>
        </div>
      </main>
    </div>
  )
}
