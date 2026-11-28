'use client'
import { useEffect, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Bot, CheckCircle2, KeyRound, Mail, Monitor, Moon, Palette, Slack, Sun, User, XCircle } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { getCurrentUser, setCurrentUser, type UserData } from '@/lib/auth'
import { useTheme, type ThemeChoice } from '@/lib/theme'
import { useToast } from '@/hooks/useToast'
import { apiError, Badge, Button, Card, CardHeader, Field, Input, PageHeader } from '@/components/ui/kit'

interface System { ai_scoring: boolean; email_sending: boolean; slack_digest: boolean; environment: string }

function Integration({ icon, name, on, onText, offText }: { icon: React.ReactNode; name: string; on?: boolean; onText: string; offText: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-border p-4">
      <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg bg-elevated text-text-secondary">{icon}</div>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <p className="text-[13px] font-semibold text-text-primary">{name}</p>
          {on === undefined ? null : on ? <Badge tone="success"><CheckCircle2 className="h-3 w-3" /> Active</Badge> : <Badge><XCircle className="h-3 w-3" /> Not set up</Badge>}
        </div>
        <p className="mt-1 text-xs leading-relaxed text-text-secondary">{on ? onText : offText}</p>
      </div>
    </div>
  )
}

export default function SettingsPage() {
  const toast = useToast()
  const { choice, setTheme } = useTheme()
  const [user, setUser] = useState<UserData | null>(null)
  const [profile, setProfile] = useState({ full_name: '', company: '' })
  const [pw, setPw] = useState({ current_password: '', new_password: '', confirm: '' })
  const [pwError, setPwError] = useState<string | null>(null)
  const { data: sys } = useQuery<System>({ queryKey: ['system'], queryFn: async () => (await api.get('/dashboard/system')).data })

  useEffect(() => {
    const u = getCurrentUser()
    setUser(u)
    if (u) setProfile({ full_name: u.full_name, company: u.company ?? '' })
  }, [])

  const saveProfile = useMutation({
    mutationFn: async () => (await api.patch('/auth/me', profile)).data as UserData,
    onSuccess: (u) => { setCurrentUser(u); setUser(u); toast.success({ title: 'Profile saved', message: 'New outreach drafts are signed with these details.' }) },
    onError: (e) => toast.error({ title: 'Not saved', message: apiError(e) }),
  })
  const changePassword = useMutation({
    mutationFn: async () => api.post('/auth/change-password', { current_password: pw.current_password, new_password: pw.new_password }),
    onSuccess: () => { setPw({ current_password: '', new_password: '', confirm: '' }); toast.success('Password changed') },
    onError: (e) => setPwError(apiError(e, 'Could not change the password')),
  })
  const submitPassword = (e: React.FormEvent) => {
    e.preventDefault()
    setPwError(null)
    if (pw.new_password.length < 8) return setPwError('The new password needs at least 8 characters')
    if (pw.new_password !== pw.confirm) return setPwError('The new passwords don’t match')
    changePassword.mutate()
  }

  const themes: { value: ThemeChoice; label: string; icon: React.ReactNode }[] = [
    { value: 'light', label: 'Light', icon: <Sun className="h-4 w-4" /> },
    { value: 'dark', label: 'Dark', icon: <Moon className="h-4 w-4" /> },
    { value: 'system', label: 'Match system', icon: <Monitor className="h-4 w-4" /> },
  ]

  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid gap-5 xl:grid-cols-2">
        <Card className="overflow-hidden">
          <CardHeader title="Profile" icon={<User className="h-4 w-4 text-brand-soft" />} />
          <form className="space-y-4 p-5" onSubmit={(e) => { e.preventDefault(); saveProfile.mutate() }}>
            <Field label="Full name" hint="Outreach drafts are signed with your name."><Input required value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} /></Field>
            <Field label="Company"><Input value={profile.company} onChange={(e) => setProfile({ ...profile, company: e.target.value })} placeholder="Your company" /></Field>
            <Field label="Email" hint="Used to sign in. Contact support to change it."><Input value={user?.email ?? ''} disabled /></Field>
            <Button type="submit" loading={saveProfile.isPending}>Save profile</Button>
          </form>
        </Card>

        <div className="space-y-5">
          <Card className="overflow-hidden">
            <CardHeader title="Appearance" icon={<Palette className="h-4 w-4 text-brand-soft" />} />
            <div className="grid grid-cols-3 gap-3 p-5">
              {themes.map((t) => (
                <button key={t.value} onClick={() => setTheme(t.value)}
                  className={cn('flex flex-col items-center gap-2 rounded-xl border p-4 text-[13px] font-medium transition-colors',
                    choice === t.value ? 'border-brand bg-brand/10 text-brand-soft' : 'border-border text-text-secondary hover:bg-elevated')}>
                  {t.icon}{t.label}
                </button>
              ))}
            </div>
          </Card>

          <Card className="overflow-hidden">
            <CardHeader title="Change password" icon={<KeyRound className="h-4 w-4 text-brand-soft" />} />
            <form className="space-y-3 p-5" onSubmit={submitPassword}>
              <Field label="Current password"><Input type="password" required value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} /></Field>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label="New password"><Input type="password" required value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} /></Field>
                <Field label="Repeat new password"><Input type="password" required value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} /></Field>
              </div>
              {pwError && <p className="text-[13px] text-critical">{pwError}</p>}
              <Button type="submit" variant="secondary" loading={changePassword.isPending}>Change password</Button>
            </form>
          </Card>
        </div>

        <Card className="overflow-hidden xl:col-span-2">
          <CardHeader title="Integrations" action={sys && <Badge>{sys.environment}</Badge>} />
          <div className="grid gap-3 p-5 md:grid-cols-3">
            <Integration icon={<Bot className="h-4 w-4" />} name="AI scoring & drafting" on={sys?.ai_scoring}
              onText="Candidates are scored and messages written by AI (OpenRouter)."
              offText="Set OPENROUTER_API_KEY on the server to turn on AI. Until then ARIA uses clearly labelled formula scores and templates, and sends no candidate data anywhere." />
            <Integration icon={<Mail className="h-4 w-4" />} name="Email sending" on={sys?.email_sending}
              onText="‘Send email’ in Outreach delivers through SendGrid."
              offText="Set SENDGRID_API_KEY to send from ARIA. Until then, copy messages into your own email and mark them as sent." />
            <Integration icon={<Slack className="h-4 w-4" />} name="Slack weekly digest" on={sys?.slack_digest}
              onText="A weekly summary is posted to your Slack channel."
              offText="Set SLACK_BOT_TOKEN and SLACK_CHANNEL_ID to get a Monday summary in Slack." />
          </div>
        </Card>
      </div>
      <p className="mt-6 text-center text-[11px] text-text-muted">ARIA by DW SYSTEMS</p>
    </>
  )
}
