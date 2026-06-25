'use client'
import { useState } from 'react'
import { User, Sliders, Plug, Lock } from 'lucide-react'
import { getCurrentUser } from '@/lib/auth'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'

const tabs = [
  { id: 'profile', label: 'Profile', icon: User },
  { id: 'aria', label: 'ARIA Config', icon: Sliders },
  { id: 'integrations', label: 'Integrations', icon: Plug },
  { id: 'security', label: 'Security', icon: Lock },
] as const

type TabId = (typeof tabs)[number]['id']

export default function SettingsPage() {
  const user = getCurrentUser()
  const toast = useToast()
  const [active, setActive] = useState<TabId>('profile')
  const [pwd, setPwd] = useState({ current: '', next: '' })
  const [weights, setWeights] = useState({ technical: 35, experience: 25, culture: 20, assessment: 15, availability: 5 })

  const changePassword = async () => {
    try {
      await api.post('/auth/change-password', {
        current_password: pwd.current,
        new_password: pwd.next,
      })
      toast.success('Password updated')
      setPwd({ current: '', next: '' })
    } catch (e: any) {
      toast.error(e?.response?.data?.detail || 'Failed to change password')
    }
  }

  return (
    <div className="max-w-5xl space-y-5">
      <div>
        <h1 className="text-text-primary text-2xl font-bold">Settings</h1>
        <p className="text-text-muted text-sm mt-1">Manage your account, ARIA behavior, and integrations.</p>
      </div>

      <div className="grid grid-cols-[200px_1fr] gap-5">
        <nav className="space-y-1">
          {tabs.map((t) => {
            const Icon = t.icon
            return (
              <button
                key={t.id}
                onClick={() => setActive(t.id)}
                className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition-all ${
                  active === t.id
                    ? 'bg-purple-600/20 text-purple-300 border border-purple-600/30'
                    : 'text-text-secondary hover:bg-elevated'
                }`}
              >
                <Icon className="w-4 h-4" />
                {t.label}
              </button>
            )
          })}
        </nav>

        <div className="bg-card border border-border rounded-xl p-6">
          {active === 'profile' && (
            <div className="space-y-4">
              <h2 className="text-text-primary font-semibold">Profile</h2>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Full name</label>
                <input defaultValue={user?.full_name} className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm" />
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Email</label>
                <input defaultValue={user?.email} disabled className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-muted text-sm" />
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Company</label>
                <input defaultValue={user?.company || ''} className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm" />
              </div>
              <button onClick={() => toast.success('Profile saved')} className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium">
                Save changes
              </button>
            </div>
          )}

          {active === 'aria' && (
            <div className="space-y-4">
              <h2 className="text-text-primary font-semibold">ARIA Scoring Weights</h2>
              <p className="text-text-muted text-sm">Tune how much each dimension counts in candidate scores.</p>
              {Object.entries(weights).map(([k, v]) => (
                <div key={k}>
                  <div className="flex items-center justify-between mb-1">
                    <label className="text-text-secondary text-sm capitalize">{k}</label>
                    <span className="text-purple-300 text-xs font-mono">{v}%</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={100}
                    value={v}
                    onChange={(e) => setWeights({ ...weights, [k]: +e.target.value })}
                    className="w-full accent-purple-600"
                  />
                </div>
              ))}
              <button onClick={() => toast.success('Weights saved')} className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium">
                Save weights
              </button>
            </div>
          )}

          {active === 'integrations' && (
            <div className="space-y-4">
              <h2 className="text-text-primary font-semibold">Integrations</h2>
              {[
                { name: 'SendGrid', desc: 'Send outreach emails', connected: true },
                { name: 'Slack', desc: 'Daily digest notifications', connected: false },
                { name: 'Google OAuth', desc: 'Single sign-on', connected: true },
                { name: 'LinkedIn', desc: 'Candidate sourcing (coming soon)', connected: false },
              ].map((i) => (
                <div key={i.name} className="flex items-center justify-between p-4 bg-elevated border border-border rounded-lg">
                  <div>
                    <p className="text-text-primary text-sm font-semibold">{i.name}</p>
                    <p className="text-text-muted text-xs">{i.desc}</p>
                  </div>
                  <button className={`px-3 py-1.5 rounded-lg text-xs font-medium ${i.connected ? 'bg-green-600/20 text-green-300 border border-green-600/30' : 'bg-purple-600 text-white'}`}>
                    {i.connected ? 'Connected' : 'Connect'}
                  </button>
                </div>
              ))}
            </div>
          )}

          {active === 'security' && (
            <div className="space-y-4">
              <h2 className="text-text-primary font-semibold">Change Password</h2>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Current password</label>
                <input
                  type="password"
                  value={pwd.current}
                  onChange={(e) => setPwd({ ...pwd, current: e.target.value })}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm"
                />
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">New password</label>
                <input
                  type="password"
                  value={pwd.next}
                  onChange={(e) => setPwd({ ...pwd, next: e.target.value })}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm"
                />
              </div>
              <button onClick={changePassword} disabled={!pwd.current || !pwd.next} className="px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg text-sm font-medium">
                Update password
              </button>

              <h2 className="text-text-primary font-semibold pt-4 border-t border-border">Active Sessions</h2>
              <div className="bg-elevated border border-border rounded-lg p-4 text-text-secondary text-sm">
                Current browser session · {new Date().toLocaleString()}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
