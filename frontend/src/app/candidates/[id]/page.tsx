'use client'
import { useEffect, useMemo, useState } from 'react'
import Link from 'next/link'
import { useParams, useRouter } from 'next/navigation'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Brain, Briefcase, CheckCircle, ChevronDown, Clock, ExternalLink, FileText, Mail, MapPin, MessageCircle,
  Pencil, Phone, Send, Trash2, Upload, XCircle } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/useToast'
import { useAppStore } from '@/store/useAppStore'
import { ago, EVALUATION_STATUS, MESSAGE_STATUS, REJECT_REASONS } from '@/lib/format'
import { apiError, Avatar, Badge, Button, Callout, Card, CardHeader, DimBar, Empty, Field, Input, Modal, ScoreRing,
  SkillPill } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Candidate {
  id: string; full_name: string; email?: string | null; phone?: string | null; location?: string | null
  current_company?: string | null; current_role?: string | null; years_experience: number; skills: string[]
  bio?: string | null; resume_text?: string | null; linkedin_url?: string | null; github_url?: string | null
  assessment_score: number; source: string; created_at: string
}
interface Evaluation {
  id: string; job_role_id: string; overall_score: number; technical_score: number; experience_score: number
  culture_score: number; assessment_score: number; availability_score: number; similarity_score: number
  dimension_breakdown: Record<string, unknown>; llm_summary?: string | null; llm_recommendation?: string | null
  status: string; evaluated_by: string; updated_at: string
}
interface Job { id: string; title: string; required_skills: string[]; nice_to_have_skills: string[]; min_experience: number; max_experience: number }
interface Message { id: string; candidate_id: string; subject?: string | null; body: string; status: string; ab_variant?: string | null; created_at: string; sent_at?: string | null }

const DIMENSIONS: { key: keyof Evaluation; label: string; explains: string }[] = [
  { key: 'technical_score', label: 'Technical skills', explains: 'Required skills shown in real work' },
  { key: 'experience_score', label: 'Experience', explains: 'Relevant years and seniority against the role' },
  { key: 'culture_score', label: 'Working style', explains: 'Fit with the working conditions the role states' },
  { key: 'assessment_score', label: 'Assessment', explains: 'A real test or interview result, if one was recorded' },
  { key: 'availability_score', label: 'Availability', explains: 'Notice period and openness to a move' },
]
const SOURCE: Record<string, string> = { cv_upload: 'Uploaded CV', csv_import: 'CSV import', manual: 'Added manually' }

function RejectModal({ open, onClose, onConfirm, busy }: { open: boolean; onClose: () => void; busy: boolean; onConfirm: (reason: string | null) => void }) {
  const [reason, setReason] = useState<string | null>(null)
  useEffect(() => { if (open) setReason(null) }, [open])
  return (
    <Modal open={open} onClose={onClose} title="Reject candidate" width={500}
      subtitle="Why isn't this candidate a fit? ARIA uses your reason to improve its scoring for this role."
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button>
        <Button variant="danger" loading={busy} onClick={() => onConfirm(reason)} icon={<XCircle className="h-3.5 w-3.5" />}>
          {reason ? 'Reject' : 'Reject without reason'}</Button></>}>
      <div className="space-y-2">
        {REJECT_REASONS.map((r) => (
          <button key={r.value} type="button" onClick={() => setReason(r.value)}
            className={cn('flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left transition-colors',
              reason === r.value ? 'border-brand bg-brand/10' : 'border-border hover:bg-elevated')}>
            <span className={cn('flex h-4 w-4 items-center justify-center rounded-full border-[1.5px]', reason === r.value ? 'border-brand' : 'border-border-strong')}>
              {reason === r.value && <span className="h-2 w-2 rounded-full bg-brand" />}
            </span>
            <span className="flex-1 text-[13px] font-medium text-text-primary">{r.label}</span>
            <span className="text-[11px] text-text-muted">{r.dimension}</span>
          </button>
        ))}
      </div>
      <p className="mt-4 text-xs leading-relaxed text-text-muted">
        After 10 rejections with reasons for a role, ARIA lowers the weight of the dimension that keeps causing poor matches.
      </p>
    </Modal>
  )
}

function EditModal({ candidate, open, onClose }: { candidate: Candidate; open: boolean; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', location: '', current_role: '', current_company: '',
    years_experience: '', skills: '', assessment_score: '' })
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    if (open) setForm({ full_name: candidate.full_name, email: candidate.email ?? '', phone: candidate.phone ?? '',
      location: candidate.location ?? '', current_role: candidate.current_role ?? '', current_company: candidate.current_company ?? '',
      years_experience: String(candidate.years_experience ?? ''), skills: candidate.skills.join(', '),
      assessment_score: candidate.assessment_score ? String(candidate.assessment_score) : '' })
  }, [open, candidate])
  const save = useMutation({
    mutationFn: async () => (await api.patch(`/candidates/${candidate.id}`, {
      full_name: form.full_name.trim(), email: form.email.trim() || null, phone: form.phone.trim() || null,
      location: form.location.trim() || null, current_role: form.current_role.trim() || null,
      current_company: form.current_company.trim() || null, years_experience: Number(form.years_experience) || 0,
      skills: form.skills.split(/[,;]/).map((s) => s.trim()).filter(Boolean),
      assessment_score: form.assessment_score ? Math.max(0, Math.min(100, Number(form.assessment_score))) : 0,
    })).data,
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['candidate', candidate.id] }); qc.invalidateQueries({ queryKey: ['candidates'] }); toast.success('Candidate updated'); onClose() },
    onError: (e) => setError(apiError(e, 'Could not save')),
  })
  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [k]: e.target.value })
  return (
    <Modal open={open} onClose={onClose} title="Edit candidate" subtitle="Correct anything ARIA extracted from the CV." width={600}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button loading={save.isPending} onClick={() => save.mutate()}>Save changes</Button></>}>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2"><Field label="Full name"><Input value={form.full_name} onChange={set('full_name')} /></Field></div>
        <Field label="Email"><Input type="email" value={form.email} onChange={set('email')} /></Field>
        <Field label="Phone"><Input value={form.phone} onChange={set('phone')} /></Field>
        <Field label="Current role"><Input value={form.current_role} onChange={set('current_role')} /></Field>
        <Field label="Current company"><Input value={form.current_company} onChange={set('current_company')} /></Field>
        <Field label="Years of experience"><Input type="number" min={0} step={0.5} value={form.years_experience} onChange={set('years_experience')} /></Field>
        <Field label="Location"><Input value={form.location} onChange={set('location')} /></Field>
        <div className="sm:col-span-2"><Field label="Skills" hint="Comma-separated"><Input value={form.skills} onChange={set('skills')} /></Field></div>
        <Field label="Assessment score (0-100)" hint="Only a real test or interview result"><Input type="number" min={0} max={100} value={form.assessment_score} onChange={set('assessment_score')} /></Field>
      </div>
      {error && <p className="mt-4 text-[13px] text-critical">{error}</p>}
    </Modal>
  )
}

export default function CandidateProfilePage() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const qc = useQueryClient()
  const toast = useToast()
  const currentRole = useAppStore((s) => s.currentJobRole)
  const [roleId, setRoleId] = useState<string | null>(null)
  const [rejecting, setRejecting] = useState(false)
  const [editing, setEditing] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [cvOpen, setCvOpen] = useState(false)

  const { data: c, isLoading, isError } = useQuery<Candidate>({ queryKey: ['candidate', id], queryFn: async () => (await api.get(`/candidates/${id}`)).data, retry: false })
  const { data: evals } = useQuery<Evaluation[]>({ queryKey: ['candidate', id, 'evaluations'], queryFn: async () => (await api.get(`/candidates/${id}/evaluation`)).data, enabled: !!c })
  const { data: jobs } = useQuery<Job[]>({ queryKey: ['jobs'], queryFn: async () => (await api.get('/jobs')).data })
  const { data: messages } = useQuery<Message[]>({ queryKey: ['outreach', 'messages'], queryFn: async () => (await api.get('/outreach/messages')).data })

  useEffect(() => {
    if (!evals?.length || roleId) return
    setRoleId(evals.find((e) => e.job_role_id === currentRole?.id)?.job_role_id ?? evals[0].job_role_id)
  }, [evals, roleId, currentRole])

  const ev = evals?.find((e) => e.job_role_id === roleId)
  const job = jobs?.find((j) => j.id === roleId)
  const jobTitle = (jid: string) => jobs?.find((j) => j.id === jid)?.title ?? 'Role'
  const myMessages = useMemo(() => (messages ?? []).filter((m) => m.candidate_id === id), [messages, id])
  const required = useMemo(() => new Set((job?.required_skills ?? []).map((s) => s.toLowerCase())), [job])
  const assessed = ev ? ev.dimension_breakdown?.assessment_assessed !== false : false
  const byFormula = ev?.evaluated_by === 'aria-fallback'

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['candidate', id] })
    qc.invalidateQueries({ queryKey: ['dashboard'] })
    qc.invalidateQueries({ queryKey: ['shortlist-map'] })
  }
  const approve = useMutation({
    mutationFn: async () => (await api.patch(`/evaluations/${ev!.id}/approve`)).data,
    onSuccess: () => {
      toast.success({ title: 'Approved', message: 'The Engager is drafting a personal message. Review it before anything is sent.' })
      refresh()
      setTimeout(() => qc.invalidateQueries({ queryKey: ['outreach'] }), 4000)
    },
    onError: (e) => toast.error({ title: 'Could not approve', message: apiError(e) }),
  })
  const reject = useMutation({
    mutationFn: async (reason: string | null) => (await api.patch(`/evaluations/${ev!.id}/reject`, reason ? { reason } : undefined)).data,
    onSuccess: (_, reason) => { toast.info({ title: 'Rejected', message: reason ? 'Thanks: ARIA will learn from this reason.' : undefined }); setRejecting(false); refresh() },
    onError: (e) => toast.error({ title: 'Could not reject', message: apiError(e) }),
  })
  const remove = useMutation({
    mutationFn: async () => api.delete(`/candidates/${id}`),
    onSuccess: () => { toast.success(`${c?.full_name} was permanently deleted`); qc.invalidateQueries({ queryKey: ['candidates'] }); refresh(); router.push('/discovery') },
    onError: (e) => toast.error({ title: 'Could not delete', message: apiError(e) }),
  })

  if (isLoading) return <div className="grid gap-5 lg:grid-cols-[320px_1fr]"><Skeleton className="h-[640px] rounded-xl" /><Skeleton className="h-[640px] rounded-xl" /></div>
  if (isError || !c) return <Card><Empty icon={<XCircle className="h-5 w-5" />} title="Candidate not found" body="It may have been deleted, or it belongs to another account." action={<Button variant="ghost" onClick={() => router.push('/discovery')}>Back to Talent Discovery</Button>} /></Card>

  const status = ev ? EVALUATION_STATUS[ev.status] ?? { label: ev.status, tone: 'neutral' as const } : null
  const decided = ev && (ev.status === 'approved' || ev.status === 'rejected')

  return (
    <>
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <button onClick={() => router.back()} className="flex items-center gap-1.5 text-[13px] text-text-muted hover:text-text-primary"><ArrowLeft className="h-3.5 w-3.5" /> Back</button>
        <span className="text-border">|</span>
        <h1 className="text-base font-semibold text-text-primary">{c.full_name} <span className="font-normal text-text-secondary">— Candidate profile</span></h1>
        {status && <Badge tone={status.tone}>{status.label}</Badge>}
        <div className="flex-1" />
        {ev && !decided && <>
          <Button variant="ghost" onClick={() => setRejecting(true)} icon={<XCircle className="h-3.5 w-3.5" />}>Reject</Button>
          <Button loading={approve.isPending} onClick={() => approve.mutate()} icon={<CheckCircle className="h-3.5 w-3.5" />}>Approve for outreach</Button>
        </>}
        {ev?.status === 'approved' && <Button onClick={() => router.push('/outreach')} icon={<Send className="h-3.5 w-3.5" />}>Open outreach</Button>}
        {ev?.status === 'rejected' && <Button variant="ghost" loading={approve.isPending} onClick={() => approve.mutate()}>Approve instead</Button>}
      </div>

      <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
        <Card className="h-fit space-y-5 p-6">
          <div className="flex flex-col items-center gap-1.5 text-center">
            <Avatar name={c.full_name} size={72} className="mb-1 border-0 bg-gradient-to-br from-brand to-info text-white shadow-brand" />
            <p className="text-xl font-bold text-text-primary">{c.full_name}</p>
            <p className="text-sm text-text-secondary">{c.current_role || 'Role not set'}</p>
            {c.current_company && <p className="text-xs text-text-muted">Currently @ {c.current_company}</p>}
          </div>
          <div className="h-px bg-border" />
          {ev ? (
            <div className="flex flex-col items-center gap-4">
              <div className="flex w-full items-center justify-between">
                <span className="label-caps">ARIA match</span>
                {evals && evals.length > 1 ? (
                  <div className="relative">
                    <select value={roleId ?? ''} onChange={(e) => setRoleId(e.target.value)}
                      className="cursor-pointer appearance-none rounded-md border border-border bg-elevated py-1 pl-2 pr-6 text-[11px] font-medium text-text-primary">
                      {evals.map((e) => <option key={e.job_role_id} value={e.job_role_id}>{jobTitle(e.job_role_id)}</option>)}
                    </select>
                    <ChevronDown className="pointer-events-none absolute right-1.5 top-1/2 h-3 w-3 -translate-y-1/2 text-text-muted" />
                  </div>
                ) : <span className="max-w-[150px] truncate text-[11px] text-text-muted">{jobTitle(ev.job_role_id)}</span>}
              </div>
              <ScoreRing score={ev.overall_score} size={96} label="match" />
              <div className="w-full space-y-2.5">
                {DIMENSIONS.map((d) => (
                  <DimBar key={d.key} label={d.label} hint={d.explains}
                    value={d.key === 'assessment_score' && !assessed ? null : (ev[d.key] as number)} />
                ))}
              </div>
              <Badge tone={byFormula ? 'warning' : 'brand'}>{byFormula ? 'Formula score (AI not configured)' : 'Scored by AI'}</Badge>
            </div>
          ) : (
            <Callout tone="info" title="Not scored yet">Score this candidate against a role from Talent Discovery (&ldquo;Score new&rdquo;) or create a role.</Callout>
          )}
          <div className="h-px bg-border" />
          <ul className="space-y-2.5 text-[12.5px] text-text-secondary">
            {c.location && <li className="flex gap-2.5"><MapPin className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" />{c.location}</li>}
            <li className="flex gap-2.5"><Briefcase className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" />{c.years_experience ? `${c.years_experience} years experience` : 'Experience unknown'}</li>
            {c.email && <li className="flex gap-2.5"><Mail className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" /><a href={`mailto:${c.email}`} className="truncate hover:text-brand-soft">{c.email}</a></li>}
            {c.phone && <li className="flex gap-2.5"><Phone className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" />{c.phone}</li>}
            {c.linkedin_url && <li className="flex gap-2.5"><ExternalLink className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" /><a href={c.linkedin_url.startsWith('http') ? c.linkedin_url : `https://${c.linkedin_url}`} target="_blank" rel="noreferrer" className="truncate hover:text-brand-soft">LinkedIn</a></li>}
            {c.github_url && <li className="flex gap-2.5"><ExternalLink className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" /><a href={c.github_url.startsWith('http') ? c.github_url : `https://${c.github_url}`} target="_blank" rel="noreferrer" className="truncate hover:text-brand-soft">GitHub</a></li>}
            <li className="flex gap-2.5"><Upload className="mt-0.5 h-3.5 w-3.5 flex-shrink-0 text-text-muted" />{SOURCE[c.source] ?? c.source} · added {ago(c.created_at)}</li>
          </ul>
          {ev && (ev.llm_summary || ev.llm_recommendation) && (
            <div className="rounded-lg border-l-4 border-brand bg-elevated p-4">
              <div className="mb-2 flex items-center gap-1.5"><Brain className="h-3 w-3 text-brand-soft" /><span className="label-caps text-brand-soft">ARIA Evaluator says</span></div>
              {ev.llm_summary && <p className="text-[12.5px] leading-relaxed text-text-primary">{ev.llm_summary}</p>}
              {ev.llm_recommendation && <p className="mt-2 text-[12px] leading-relaxed text-text-secondary">{ev.llm_recommendation}</p>}
            </div>
          )}
        </Card>

        <div className="min-w-0 space-y-5">
          <Card className="p-5">
            <h2 className="mb-4 text-[15px] font-semibold text-text-primary">Skills</h2>
            {c.skills.length ? (
              <>
                <div className="flex flex-wrap gap-2">
                  {c.skills.map((s) => <SkillPill key={s} highlight={required.has(s.toLowerCase())}>{s}</SkillPill>)}
                </div>
                {job && (
                  <p className="mt-3 text-xs text-text-secondary">
                    <span className="font-semibold text-success">{c.skills.filter((s) => required.has(s.toLowerCase())).length} of {job.required_skills.length}</span> required skills for {job.title}
                    {job.required_skills.filter((s) => !c.skills.some((x) => x.toLowerCase() === s.toLowerCase())).length > 0 &&
                      <> · missing: {job.required_skills.filter((s) => !c.skills.some((x) => x.toLowerCase() === s.toLowerCase())).join(', ')}</>}
                  </p>
                )}
              </>
            ) : <p className="text-[13px] text-text-muted">No skills recorded. <button onClick={() => setEditing(true)} className="font-semibold text-brand-soft hover:underline">Add skills</button></p>}
          </Card>

          {ev && (
            <Card className="overflow-hidden">
              <CardHeader title="ARIA evaluation breakdown" icon={<Brain className="h-4 w-4 text-brand-soft" />}
                action={<span className="text-xs text-text-muted">updated {ago(ev.updated_at)}</span>} />
              <table className="w-full text-left">
                <thead><tr className="border-b border-border bg-elevated/40">{['Dimension', 'Score', 'What it measures'].map((h) => <th key={h} className="label-caps px-5 py-2.5">{h}</th>)}</tr></thead>
                <tbody>
                  {DIMENSIONS.map((d) => {
                    const v = d.key === 'assessment_score' && !assessed ? null : (ev[d.key] as number)
                    return (
                      <tr key={d.key} className="border-b border-border/60 last:border-0">
                        <td className="px-5 py-3 text-[13px] font-medium text-text-primary">{d.label}</td>
                        <td className="px-5 py-3">{v === null ? <Badge>not assessed</Badge> : <Badge tone={v >= 85 ? 'brand' : v >= 70 ? 'info' : v >= 55 ? 'warning' : 'danger'}>{Math.round(v)}%</Badge>}</td>
                        <td className="px-5 py-3 text-xs text-text-secondary">{d.explains}</td>
                      </tr>
                    )
                  })}
                  <tr><td className="px-5 py-3 text-[13px] font-medium text-text-primary">Profile similarity</td>
                    <td className="px-5 py-3"><Badge tone="info">{Math.round(ev.similarity_score * 100)}%</Badge></td>
                    <td className="px-5 py-3 text-xs text-text-secondary">How closely the profile&apos;s meaning matches the role (15% of the overall score)</td></tr>
                </tbody>
              </table>
            </Card>
          )}

          <Card className="overflow-hidden">
            <CardHeader title="Outreach" icon={<MessageCircle className="h-4 w-4 text-success" />}
              action={myMessages.length > 0 && <Link href="/outreach" className="text-xs font-semibold text-brand-soft hover:underline">Open in Outreach →</Link>} />
            {myMessages.length ? myMessages.map((m) => {
              const st = MESSAGE_STATUS[m.status] ?? { label: m.status, tone: 'neutral' as const }
              return (
                <div key={m.id} className="border-b border-border/60 px-5 py-4 last:border-0">
                  <div className="mb-2 flex flex-wrap items-center gap-2">
                    <span className="text-[13px] font-semibold text-text-primary">{m.subject || 'No subject'}</span>
                    <Badge tone={st.tone}>{st.label}</Badge>
                    {m.ab_variant && <Badge>Tone {m.ab_variant === 'A' ? 'A · warm' : 'B · direct'}</Badge>}
                    <span className="ml-auto text-[11px] text-text-muted">{m.sent_at ? `sent ${ago(m.sent_at)}` : `drafted ${ago(m.created_at)}`}</span>
                  </div>
                  <p className="line-clamp-3 whitespace-pre-line text-[13px] leading-relaxed text-text-secondary">{m.body}</p>
                </div>
              )
            }) : (
              <p className="px-5 py-6 text-[13px] text-text-secondary">
                {ev?.status === 'approved' ? 'The Engager is drafting a message. It appears here and in Outreach shortly.'
                  : 'Approve this candidate and ARIA drafts a personal message for you to review.'}
              </p>
            )}
          </Card>

          <Card className="overflow-hidden">
            <button onClick={() => setCvOpen(!cvOpen)} className="flex w-full items-center gap-2 px-5 py-4 text-left">
              <FileText className="h-4 w-4 text-text-muted" />
              <span className="flex-1 text-[15px] font-semibold text-text-primary">{c.resume_text ? 'CV' : 'Summary'}</span>
              {(c.resume_text || c.bio) && <ChevronDown className={cn('h-4 w-4 text-text-muted transition-transform', cvOpen && 'rotate-180')} />}
            </button>
            {(c.resume_text || c.bio) ? (cvOpen ? (
              <pre className="max-h-[520px] overflow-auto whitespace-pre-wrap border-t border-border px-5 py-4 font-sans text-[13px] leading-relaxed text-text-secondary">{c.resume_text || c.bio}</pre>
            ) : <p className="line-clamp-2 border-t border-border px-5 py-3 text-[13px] text-text-muted">{(c.resume_text || c.bio || '').slice(0, 220)}…</p>)
              : <p className="border-t border-border px-5 py-3 text-[13px] text-text-muted">No CV on file. Upload one from Talent Discovery to give the Evaluator more to read.</p>}
          </Card>

          <div className="flex flex-wrap items-center gap-2">
            <Button variant="ghost" onClick={() => setEditing(true)} icon={<Pencil className="h-3.5 w-3.5" />}>Edit details</Button>
            <Button variant="danger" onClick={() => setDeleting(true)} icon={<Trash2 className="h-3.5 w-3.5" />}>Delete candidate</Button>
            <span className="ml-auto flex items-center gap-1 text-[11px] text-text-muted"><Clock className="h-3 w-3" /> Added {ago(c.created_at)}</span>
          </div>
        </div>
      </div>

      <RejectModal open={rejecting} onClose={() => setRejecting(false)} busy={reject.isPending} onConfirm={(r) => reject.mutate(r)} />
      <EditModal candidate={c} open={editing} onClose={() => setEditing(false)} />
      <Modal open={deleting} onClose={() => setDeleting(false)} title={`Delete ${c.full_name}?`} width={460}
        footer={<><Button variant="ghost" onClick={() => setDeleting(false)}>Cancel</Button>
          <Button variant="danger" loading={remove.isPending} onClick={() => remove.mutate()} icon={<Trash2 className="h-3.5 w-3.5" />}>Delete permanently</Button></>}>
        <p className="text-[13px] leading-relaxed text-text-secondary">
          This erases the candidate, their CV, every evaluation and every message. Use it for privacy requests. It can&apos;t be undone.
        </p>
      </Modal>
    </>
  )
}
