'use client'
import { useEffect, useState } from 'react'
import { UserPlus, Mail, MoreVertical, X } from 'lucide-react'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'

interface Member {
  id: string
  invited_email: string
  role: string
  status: string
  invited_at: string
  joined_at: string | null
}

export default function TeamPage() {
  const toast = useToast()
  const [members, setMembers] = useState<Member[]>([])
  const [loading, setLoading] = useState(true)
  const [showInvite, setShowInvite] = useState(false)
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteRole, setInviteRole] = useState('recruiter')

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/team/members')
      setMembers(data)
    } catch {
      setMembers([])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const invite = async () => {
    try {
      await api.post('/team/invite', { email: inviteEmail, role: inviteRole })
      toast.success({ title: 'Invite sent', message: inviteEmail })
      setInviteEmail('')
      setShowInvite(false)
      load()
    } catch (e: any) {
      toast.error(e?.response?.data?.detail || 'Failed to send invite')
    }
  }

  const updateRole = async (id: string, role: string) => {
    await api.patch(`/team/members/${id}/role`, { role })
    toast.success('Role updated')
    load()
  }

  const remove = async (id: string) => {
    await api.delete(`/team/members/${id}`)
    toast.success('Member removed')
    load()
  }

  const active = members.filter((m) => m.status === 'active' || m.joined_at)
  const pending = members.filter((m) => m.status === 'pending' && !m.joined_at)

  return (
    <div className="max-w-5xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-text-primary text-2xl font-bold">Team</h1>
          <p className="text-text-muted text-sm mt-1">Manage your team members and pending invitations.</p>
        </div>
        <button
          onClick={() => setShowInvite(true)}
          className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium"
        >
          <UserPlus className="w-4 h-4" />
          Invite member
        </button>
      </div>

      {/* Active members */}
      <div className="bg-card border border-border rounded-xl">
        <div className="px-5 py-4 border-b border-border">
          <h2 className="text-text-primary font-semibold">Active members ({active.length})</h2>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-border">
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Member</th>
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Role</th>
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Joined</th>
              <th className="px-5 py-3" />
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={4} className="text-center text-text-muted py-6 text-sm">Loading...</td></tr>
            )}
            {!loading && active.length === 0 && (
              <tr><td colSpan={4} className="text-center text-text-muted py-6 text-sm">No active members yet.</td></tr>
            )}
            {active.map((m) => (
              <tr key={m.id} className="border-b border-border last:border-0 hover:bg-elevated/40">
                <td className="px-5 py-3">
                  <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-full bg-purple-600/40 flex items-center justify-center">
                      <span className="text-purple-200 text-xs font-bold">{m.invited_email.charAt(0).toUpperCase()}</span>
                    </div>
                    <span className="text-text-primary text-sm">{m.invited_email}</span>
                  </div>
                </td>
                <td className="px-5 py-3">
                  <select
                    value={m.role}
                    onChange={(e) => updateRole(m.id, e.target.value)}
                    className="bg-elevated border border-border rounded px-2 py-1 text-text-primary text-xs"
                  >
                    <option value="admin">Admin</option>
                    <option value="recruiter">Recruiter</option>
                    <option value="viewer">Viewer</option>
                  </select>
                </td>
                <td className="px-5 py-3 text-text-secondary text-sm">
                  {m.joined_at ? new Date(m.joined_at).toLocaleDateString() : '—'}
                </td>
                <td className="px-5 py-3 text-right">
                  <button onClick={() => remove(m.id)} className="text-text-muted hover:text-red-400">
                    <X className="w-4 h-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pending invites */}
      <div className="bg-card border border-border rounded-xl">
        <div className="px-5 py-4 border-b border-border flex items-center gap-2">
          <Mail className="w-4 h-4 text-yellow-400" />
          <h2 className="text-text-primary font-semibold">Pending invitations ({pending.length})</h2>
        </div>
        {pending.length === 0 ? (
          <p className="text-text-muted text-sm py-6 text-center">No pending invites.</p>
        ) : (
          <div className="divide-y divide-border">
            {pending.map((m) => (
              <div key={m.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <p className="text-text-primary text-sm">{m.invited_email}</p>
                  <p className="text-text-muted text-xs">Invited {new Date(m.invited_at).toLocaleDateString()} · {m.role}</p>
                </div>
                <button onClick={() => remove(m.id)} className="text-text-muted hover:text-red-400 text-xs">Cancel</button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Invite modal */}
      {showInvite && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="bg-card border border-border rounded-xl w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-text-primary font-semibold">Invite team member</h2>
              <button onClick={() => setShowInvite(false)} className="text-text-muted hover:text-text-primary">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-text-secondary text-sm mb-1">Email</label>
                <input
                  value={inviteEmail}
                  onChange={(e) => setInviteEmail(e.target.value)}
                  placeholder="teammate@company.com"
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm"
                />
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Role</label>
                <select
                  value={inviteRole}
                  onChange={(e) => setInviteRole(e.target.value)}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm"
                >
                  <option value="admin">Admin — full access</option>
                  <option value="recruiter">Recruiter — manage roles & outreach</option>
                  <option value="viewer">Viewer — read-only</option>
                </select>
              </div>
              <button
                onClick={invite}
                disabled={!inviteEmail}
                className="w-full px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg text-sm font-medium"
              >
                Send invitation
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
