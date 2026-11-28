'use client'
import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Ban, Brain, CheckCircle2, ChevronRight, Copy, Mail, MailX, MessageCircle, Send, ThumbsDown, ThumbsUp, Trophy } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/useToast'
import { ago, MESSAGE_STATUS, pct } from '@/lib/format'
import { apiError, Avatar, Badge, Button, Callout, Card, CardHeader, Empty, Field, Input, Modal, PageHeader, PulseDot, Textarea } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Campaign { id: string; job_role_id: string; name: string; sent_count: number; replied_count: number; created_at: string }
interface Message {
  id: string; campaign_id: string; candidate_id: string; subject?: string | null; body: string; status: string
  ab_variant?: string | null; personalization_notes: Record<string, unknown>; created_at: string; sent_at?: string | null; replied_at?: string | null
}
interface ABTest { variant_a_sends: number; variant_b_sends: number; variant_a_replies: number; variant_b_replies: number; winner?: string | null }

const notes = (m: Message) => m.personalization_notes as { candidate_name?: string; match_score?: number; reply_positive?: boolean; delivery?: string }

function MessageEditor({ message, onClose }: { message: Message | null; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  useEffect(() => { if (message) { setSubject(message.subject ?? ''); setBody(message.body) } }, [message])
  const refresh = () => { qc.invalidateQueries({ queryKey: ['outreach'] }); qc.invalidateQueries({ queryKey: ['dashboard'] }) }

  const save = useMutation({ mutationFn: async () => (await api.patch(`/outreach/messages/${message!.id}`, { subject, body })).data })
  const send = useMutation({
    mutationFn: async () => { if (dirty) await save.mutateAsync(); return (await api.patch(`/outreach/messages/${message!.id}/send`)).data },
    onSuccess: () => { toast.success({ title: 'Email sent', message: `Sent to ${notes(message!).candidate_name}.` }); refresh(); onClose() },
    onError: (e) => toast.error({ title: 'Not sent', message: apiError(e) }),
  })
  const outcome = useMutation({
    mutationFn: async (v: { outcome: string; positive?: boolean }) => (await api.patch(`/outreach/messages/${message!.id}/outcome`, v)).data,
    onSuccess: (_, v) => { toast.success({ title: { sent: 'Marked as sent', replied: 'Reply recorded', bounced: 'Marked as bounced', opted_out: 'Opt-out recorded' }[v.outcome] ?? 'Saved' }); refresh(); onClose() },
    onError: (e) => toast.error({ title: 'Could not save', message: apiError(e) }),
  })

  if (!message) return null
  const sent = !!message.sent_at
  const dirty = subject !== (message.subject ?? '') || body !== message.body
  const n = notes(message)
  const copy = async () => { await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`); toast.info('Copied: paste it into your email') }

  return (
    <Modal open={!!message} onClose={onClose} width={680}
      title={<span className="flex items-center gap-2">Message to {n.candidate_name ?? 'candidate'} <Badge tone={(MESSAGE_STATUS[message.status] ?? MESSAGE_STATUS.draft).tone}>{(MESSAGE_STATUS[message.status] ?? { label: message.status }).label}</Badge></span>}
      subtitle={<>Drafted by the Engager · tone {message.ab_variant === 'B' ? 'B (direct, professional)' : 'A (warm, casual)'} · <Link href={`/candidates/${message.candidate_id}`} className="text-brand-soft hover:underline">view profile</Link></>}
      footer={sent ? (
        <>
          <span className="mr-auto self-center text-xs text-text-muted">Sent {ago(message.sent_at)}{n.delivery === 'manual' ? ' (by you)' : ''}</span>
          {message.status !== 'replied' && <>
            <Button variant="ghost" onClick={() => outcome.mutate({ outcome: 'bounced' })} icon={<MailX className="h-3.5 w-3.5" />}>Bounced</Button>
            <Button variant="ghost" onClick={() => outcome.mutate({ outcome: 'replied', positive: false })} icon={<ThumbsDown className="h-3.5 w-3.5" />}>Replied: not interested</Button>
            <Button variant="success" onClick={() => outcome.mutate({ outcome: 'replied', positive: true })} icon={<ThumbsUp className="h-3.5 w-3.5" />}>Replied: interested</Button>
          </>}
          {message.status === 'replied' && <Button variant="danger" onClick={() => outcome.mutate({ outcome: 'opted_out' })} icon={<Ban className="h-3.5 w-3.5" />}>They asked not to be contacted</Button>}
        </>
      ) : (
        <>
          <Button variant="ghost" className="mr-auto" loading={save.isPending} disabled={!dirty}
            onClick={() => save.mutate(undefined, { onSuccess: () => { toast.success('Draft saved'); refresh() }, onError: (e) => toast.error({ title: 'Not saved', message: apiError(e) }) })}>Save draft</Button>
          <Button variant="ghost" onClick={copy} icon={<Copy className="h-3.5 w-3.5" />}>Copy</Button>
          <Button variant="secondary" onClick={() => outcome.mutate({ outcome: 'sent' })} icon={<CheckCircle2 className="h-3.5 w-3.5" />}>I sent it myself</Button>
          <Button loading={send.isPending} onClick={() => send.mutate()} icon={<Send className="h-3.5 w-3.5" />}>Send email</Button>
        </>
      )}>
      <div className="space-y-4">
        <Field label="Subject"><Input value={subject} disabled={sent} onChange={(e) => setSubject(e.target.value)} /></Field>
        <Field label="Message" hint={!sent ? 'Edit freely. Nothing is sent until you choose Send or mark it as sent.' : undefined}>
          <Textarea value={body} disabled={sent} onChange={(e) => setBody(e.target.value)} className="min-h-[260px]" />
        </Field>
        {!sent && <p className="text-xs leading-relaxed text-text-muted">
          <span className="font-semibold text-text-secondary">Send email</span> needs SendGrid set up (SENDGRID_API_KEY). Otherwise copy the text,
          send it from your own inbox, then choose <span className="font-semibold text-text-secondary">I sent it myself</span> so ARIA can track replies and the A/B test.
        </p>}
      </div>
    </Modal>
  )
}

export default function OutreachPage() {
  const [selected, setSelected] = useState<string | null>(null)
  const [open, setOpen] = useState<Message | null>(null)
  const { data: campaigns, isLoading } = useQuery<Campaign[]>({ queryKey: ['outreach', 'campaigns'], queryFn: async () => (await api.get('/outreach/campaigns')).data })
  const { data: messages } = useQuery<Message[]>({ queryKey: ['outreach', 'messages'], queryFn: async () => (await api.get('/outreach/messages')).data, refetchInterval: 15000 })
  const camp = campaigns?.find((c) => c.id === selected) ?? campaigns?.[0]
  const { data: ab } = useQuery<{ ab_test: ABTest | null }>({
    queryKey: ['outreach', 'ab', camp?.job_role_id], enabled: !!camp,
    queryFn: async () => (await api.get('/outreach/ab-tests', { params: { job_role_id: camp!.job_role_id } })).data,
  })

  const all = messages ?? []
  const sentAll = all.filter((m) => m.sent_at).length
  const repliedAll = all.filter((m) => m.replied_at).length
  const interestedAll = all.filter((m) => notes(m).reply_positive).length
  const mine = useMemo(() => all.filter((m) => m.campaign_id === camp?.id), [all, camp])
  const drafts = all.filter((m) => !m.sent_at && m.status !== 'opted_out').length
  const counts = {
    drafted: mine.length, sent: mine.filter((m) => m.sent_at).length,
    replied: mine.filter((m) => m.replied_at).length, interested: mine.filter((m) => notes(m).reply_positive).length,
  }
  const t = ab?.ab_test

  return (
    <>
      <PageHeader title="Outreach" badge={<Badge tone="success"><PulseDot className="bg-success" /> Engager drafts a message for every approval</Badge>} />

      <div className="mb-5 grid gap-4 md:grid-cols-4">
        {[
          { label: 'Waiting to send', value: drafts, sub: 'Drafts ready for your review', tone: 'text-text-primary' },
          { label: 'Messages sent', value: sentAll, sub: 'By email or marked as sent', tone: 'text-text-primary' },
          { label: 'Reply rate', value: pct(repliedAll, sentAll), sub: `${repliedAll} repl${repliedAll === 1 ? 'y' : 'ies'}`, tone: 'text-success' },
          { label: 'Interested', value: interestedAll, sub: 'Replied positively', tone: 'text-brand-soft' },
        ].map((s) => (
          <Card key={s.label} className="px-5 py-4">
            <p className="label-caps mb-2">{s.label}</p>
            <p className={cn('num text-[28px] font-extrabold leading-none', s.tone)}>{s.value}</p>
            <p className="mt-1.5 text-[11px] text-text-secondary">{s.sub}</p>
          </Card>
        ))}
      </div>

      {isLoading ? <Skeleton className="h-96 rounded-xl" /> : !campaigns?.length ? (
        <Card><Empty icon={<MessageCircle className="h-5 w-5" />} title="No outreach yet"
          body="Approve a shortlisted candidate and the Engager drafts a personal message here for you to review, edit and send."
          action={<Link href="/dashboard"><Button variant="secondary">Go to the shortlist</Button></Link>} /></Card>
      ) : (
        <div className="grid gap-5 xl:grid-cols-[340px_1fr]">
          <div className="space-y-3">
            <p className="text-sm font-semibold text-text-primary">Campaigns ({campaigns.length})</p>
            {campaigns.map((c) => {
              const ms = all.filter((m) => m.campaign_id === c.id)
              const sentN = ms.filter((m) => m.sent_at).length
              const repN = ms.filter((m) => m.replied_at).length
              const active = c.id === camp?.id
              return (
                <button key={c.id} onClick={() => setSelected(c.id)}
                  className={cn('card w-full border-l-4 p-4 text-left transition-colors', active ? 'border-brand border-l-brand' : 'border-l-border hover:border-border-strong')}>
                  <p className="mb-2 text-sm font-semibold leading-snug text-text-primary">{c.name}</p>
                  <div className="mb-3 flex gap-3 text-xs text-text-secondary">
                    <span>{ms.length} drafted</span><span className="text-border">·</span><span>{sentN} sent</span><span className="text-border">·</span><span className="text-success">{repN} replied</span>
                  </div>
                  <div className="flex h-1.5 overflow-hidden rounded-full bg-elevated">
                    <div className="bg-success" style={{ width: `${ms.length ? (repN / ms.length) * 100 : 0}%` }} />
                    <div className="bg-info" style={{ width: `${ms.length ? ((sentN - repN) / ms.length) * 100 : 0}%` }} />
                  </div>
                  <p className="mt-2 text-[11px] text-text-muted">Started {ago(c.created_at)}</p>
                </button>
              )
            })}
          </div>

          {camp && (
            <div className="min-w-0 space-y-5">
              <Card className="p-5">
                <h3 className="mb-4 text-[13px] font-semibold text-text-primary">Conversion funnel · {camp.name}</h3>
                <div className="flex items-stretch">
                  {([['Drafted', counts.drafted, 'text-brand-soft', 'bg-brand/10 border-brand/25'], ['Sent', counts.sent, 'text-info', 'bg-info/10 border-info/25'],
                    ['Replied', counts.replied, 'text-success', 'bg-success/10 border-success/25'], ['Interested', counts.interested, 'text-warning', 'bg-warning/10 border-warning/30']] as const)
                    .map(([label, value, text, box], i, arr) => (
                      <div key={label} className="flex min-w-0 flex-1 items-center">
                        <div className={cn('flex min-w-0 flex-1 flex-col items-center rounded-lg border p-3', box)}>
                          <span className="label-caps mb-1.5">{label}</span>
                          <span className={cn('num text-2xl font-extrabold leading-none', text)}>{value}</span>
                          {i > 0 && <span className="mt-1 text-[10px] text-text-muted">{pct(value, arr[i - 1][1])} of previous</span>}
                        </div>
                        {i < arr.length - 1 && <ChevronRight className="mx-1 h-4 w-4 flex-shrink-0 text-border-strong" />}
                      </div>
                    ))}
                </div>
              </Card>

              <Card className="p-5">
                <div className="mb-4 flex items-center gap-3">
                  <h3 className="text-sm font-semibold text-text-primary">A/B tone test</h3>
                  {t?.winner ? <Badge tone="success"><Trophy className="h-3 w-3" /> Tone {t.winner} won</Badge>
                    : <Badge tone="info">Running · winner after 20 sends each</Badge>}
                </div>
                <div className="grid gap-4 md:grid-cols-2">
                  {(['A', 'B'] as const).map((v) => {
                    const sends = v === 'A' ? t?.variant_a_sends ?? 0 : t?.variant_b_sends ?? 0
                    const replies = v === 'A' ? t?.variant_a_replies ?? 0 : t?.variant_b_replies ?? 0
                    const win = t?.winner === v
                    return (
                      <div key={v} className={cn('rounded-lg border p-4', win ? 'border-success bg-success/5' : 'border-border bg-elevated/50')}>
                        <div className="mb-2 flex items-center gap-2">
                          <span className={cn('flex h-6 w-6 items-center justify-center rounded text-xs font-bold', win ? 'bg-success/20 text-success' : 'bg-card text-text-muted')}>{v}</span>
                          <span className="text-[13px] font-medium text-text-primary">{v === 'A' ? 'Warm, casual' : 'Direct, professional'}</span>
                        </div>
                        <div className="flex gap-5 text-xs text-text-secondary">
                          <span>Sent <span className="font-semibold text-text-primary">{sends}</span></span>
                          <span>Replies <span className="font-semibold text-text-primary">{replies}</span></span>
                          <span>Reply rate <span className="font-semibold text-text-primary">{pct(replies, sends)}</span></span>
                        </div>
                        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-card"><div className="h-full bg-brand" style={{ width: `${Math.min(100, (sends / 20) * 100)}%` }} /></div>
                        <p className="mt-1 text-[10px] text-text-muted">{Math.max(0, 20 - sends)} more sends before a winner can be picked</p>
                      </div>
                    )
                  })}
                </div>
              </Card>

              <Card className="overflow-hidden">
                <CardHeader title="Recipients" action={<span className="text-xs text-text-muted">{mine.length} message{mine.length === 1 ? '' : 's'}</span>} />
                {!mine.length ? <Empty title="No messages in this campaign yet" /> : (
                  <table className="w-full text-left">
                    <thead><tr className="border-b border-border bg-elevated/40">{['Candidate', 'Status', 'Tone', 'Sent', 'Replied', 'Match', ''].map((h, i) => <th key={i} className="label-caps px-4 py-2.5 first:pl-5">{h}</th>)}</tr></thead>
                    <tbody>
                      {mine.map((m) => {
                        const st = MESSAGE_STATUS[m.status] ?? { label: m.status, tone: 'neutral' as const }
                        const n = notes(m)
                        return (
                          <tr key={m.id} onClick={() => setOpen(m)} className="cursor-pointer border-b border-border/60 transition-colors last:border-0 hover:bg-brand/5">
                            <td className="py-3 pl-5 pr-4"><div className="flex items-center gap-2"><Avatar name={n.candidate_name} size={28} /><span className="text-[13px] font-medium text-text-primary">{n.candidate_name ?? 'Candidate'}</span></div></td>
                            <td className="px-4 py-3"><Badge tone={st.tone}>{st.label}{n.reply_positive ? ' · interested' : ''}</Badge></td>
                            <td className="px-4 py-3 text-xs text-text-secondary">{m.ab_variant ?? '—'}</td>
                            <td className="px-4 py-3 text-xs text-text-secondary">{m.sent_at ? ago(m.sent_at) : '—'}</td>
                            <td className="px-4 py-3 text-xs">{m.replied_at ? <span className="text-success">{ago(m.replied_at)}</span> : <span className="text-text-muted">—</span>}</td>
                            <td className="px-4 py-3 text-xs font-semibold text-brand-soft">{typeof n.match_score === 'number' ? `${Math.round(n.match_score)}%` : '—'}</td>
                            <td className="px-4 py-3 pr-5 text-right"><Button size="sm" variant={m.sent_at ? 'ghost' : 'primary'} icon={m.sent_at ? undefined : <Mail className="h-3 w-3" />}>{m.sent_at ? 'Update' : 'Review & send'}</Button></td>
                          </tr>
                        )
                      })}
                    </tbody>
                  </table>
                )}
              </Card>

              <Callout tone="brand" icon={<Brain className="h-4 w-4 text-brand-soft" />} title="How ARIA learns here">
                Every send and reply you record updates this campaign and the A/B test. Once each tone has 20 sends, the one with the higher
                reply rate is used for all new drafts for this role. Opted-out candidates are never contacted again.
              </Callout>
            </div>
          )}
        </div>
      )}

      <MessageEditor message={open} onClose={() => setOpen(null)} />
    </>
  )
}
