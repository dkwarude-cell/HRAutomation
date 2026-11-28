'use client'
import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Mail, Trash2, UserPlus, UsersRound } from 'lucide-react'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'
import { ago } from '@/lib/format'
import { apiError, Avatar, Badge, Button, Callout, Card, CardHeader, Empty, Field, Input, Modal, PageHeader, Select } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Member { id: string; invited_email: string; role: string; status: string; invited_at: string; joined_at?: string | null }

const ROLES = [
  { value: 'admin', label: 'Admin' },
  { value: 'recruiter', label: 'Recruiter' },
  { value: 'viewer', label: 'Viewer' },
]

export default function TeamPage() {
  const qc = useQueryClient()
  const toast = useToast()
  const [inviting, setInviting] = useState(false)
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('recruiter')
  const [error, setError] = useState<string | null>(null)
  const { data: members, isLoading } = useQuery<Member[]>({ queryKey: ['team'], queryFn: async () => (await api.get('/team/members')).data })
  const refresh = () => qc.invalidateQueries({ queryKey: ['team'] })

  const invite = useMutation({
    mutationFn: async () => (await api.post('/team/invite', { email: email.trim(), role })).data,
    onSuccess: () => { toast.success({ title: 'Invitation recorded', message: email }); setInviting(false); setEmail(''); refresh() },
    onError: (e) => setError(apiError(e, 'Could not invite')),
  })
  const changeRole = useMutation({
    mutationFn: async (v: { id: string; role: string }) => (await api.patch(`/team/members/${v.id}/role`, { role: v.role })).data,
    onSuccess: () => { toast.success('Role updated'); refresh() },
  })
  const remove = useMutation({
    mutationFn: async (id: string) => api.delete(`/team/members/${id}`),
    onSuccess: () => { toast.success('Removed'); refresh() },
  })

  const list = (members ?? []).filter((m) => m.status !== 'removed')

  return (
    <>
      <PageHeader title="Team" actions={<Button onClick={() => { setError(null); setInviting(true) }} icon={<UserPlus className="h-3.5 w-3.5" />}>Invite teammate</Button>} />
      <div className="mb-5">
        <Callout tone="info" title="How teams work today">
          Every ARIA account has its own private talent pool, roles and messages. Invitations are recorded here (and emailed when email
          sending is set up), but shared team workspaces are not available yet, so invitees should create their own account for now.
        </Callout>
      </div>
      <Card className="overflow-hidden">
        <CardHeader title="Invitations" action={<span className="text-xs text-text-muted">{list.length} people</span>} />
        {isLoading ? <div className="space-y-2 p-5">{Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-12 rounded-lg" />)}</div>
          : !list.length ? <Empty icon={<UsersRound className="h-5 w-5" />} title="No teammates invited yet" /> : (
            <table className="w-full text-left">
              <thead><tr className="border-b border-border bg-elevated/40">{['Person', 'Role', 'Status', 'Invited', ''].map((h, i) => <th key={i} className="label-caps px-4 py-2.5 first:pl-5">{h}</th>)}</tr></thead>
              <tbody>
                {list.map((m) => (
                  <tr key={m.id} className="border-b border-border/60 last:border-0">
                    <td className="py-3 pl-5 pr-4"><div className="flex items-center gap-2.5"><Avatar name={m.invited_email} size={30} /><span className="text-[13px] text-text-primary">{m.invited_email}</span></div></td>
                    <td className="px-4 py-3">
                      <Select value={m.role} onChange={(e) => changeRole.mutate({ id: m.id, role: e.target.value })} className="w-36 py-1.5 text-xs">
                        {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
                      </Select>
                    </td>
                    <td className="px-4 py-3">{m.joined_at ? <Badge tone="success">Joined</Badge> : <Badge tone="warning">Invited</Badge>}</td>
                    <td className="px-4 py-3 text-xs text-text-muted">{ago(m.invited_at)}</td>
                    <td className="px-4 py-3 pr-5 text-right"><Button size="sm" variant="danger" onClick={() => remove.mutate(m.id)} icon={<Trash2 className="h-3 w-3" />}>Remove</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
      </Card>

      <Modal open={inviting} onClose={() => setInviting(false)} title="Invite a teammate" width={460}
        footer={<><Button variant="ghost" onClick={() => setInviting(false)}>Cancel</Button><Button loading={invite.isPending} onClick={() => invite.mutate()} icon={<Mail className="h-3.5 w-3.5" />}>Send invitation</Button></>}>
        <div className="space-y-4">
          <Field label="Email"><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@company.com" autoFocus /></Field>
          <Field label="Role"><Select value={role} onChange={(e) => setRole(e.target.value)}>{ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}</Select></Field>
          {error && <p className="text-[13px] text-critical">{error}</p>}
        </div>
      </Modal>
    </>
  )
}
