'use client'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Brain, Briefcase, CheckCircle2, Circle, Clock, Eye, Mail, Star, Upload, Users, Zap } from 'lucide-react'
import api from '@/lib/api'
import { useAppStore } from '@/store/useAppStore'
import { useActivity, useMetrics, useShortlist } from '@/hooks/useDashboard'
import { ago, agentMeta, durationLabel, EVALUATION_STATUS, pct } from '@/lib/format'
import { Avatar, Badge, Button, Card, CardHeader, Empty, PulseDot, ScoreRing, SkillPill, Stat } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Prediction {
  id: string; role_title: string; predicted_month: string; confidence: number; reasoning?: string | null
}

function AgentBanner() {
  const statuses = useAppStore((s) => s.agentStatuses)
  const order = ['Scout', 'Evaluator', 'Engager', 'Predictor']
  const anyRun = statuses.some((s) => s.last_run)
  return (
    <Card className="mb-5 flex flex-wrap items-center gap-3 border-l-4 border-l-brand px-5 py-3.5">
      <div className="flex flex-1 items-center gap-3">
        <PulseDot />
        <span className="text-[13.5px] font-semibold text-text-primary">ARIA is ready</span>
        <span className="text-text-muted">—</span>
        <span className="text-[13px] text-text-secondary">{anyRun ? '4 agents working for you' : 'Agents start when you create a role'}</span>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        {order.map((name) => {
          const s = statuses.find((x) => x.name === name)
          const meta = agentMeta(name)
          return (
            <div key={name} title={meta.blurb}
              className="flex items-center gap-2 rounded-full border border-border bg-elevated px-3 py-1.5">
              <span className={`h-1.5 w-1.5 rounded-full ${meta.dot}`} />
              <span className="text-xs font-semibold text-text-primary">{name}</span>
              <span className="text-[11px] text-text-muted">{s?.last_run ? `ran ${ago(s.last_run)}` : 'idle'}</span>
            </div>
          )
        })}
      </div>
    </Card>
  )
}

function GetStarted({ hasRole, hasCandidates, hasReviewed }: { hasRole: boolean; hasCandidates: boolean; hasReviewed: boolean }) {
  const steps = [
    { done: hasRole, title: 'Create a role', body: 'Title, must-have skills and experience range.', href: null },
    { done: hasCandidates, title: 'Add candidates', body: 'Upload CVs (PDF/Word) or import a CSV.', href: '/discovery?add=1' },
    { done: hasReviewed, title: 'Review the shortlist', body: 'ARIA scores every candidate against the role.', href: null },
    { done: false, title: 'Approve and reach out', body: 'ARIA drafts a personal message for each approval.', href: '/outreach' },
  ]
  const next = steps.findIndex((s) => !s.done)
  return (
    <Card className="mb-5 overflow-hidden">
      <CardHeader title="Get started with ARIA" icon={<Zap className="h-4 w-4 text-brand-soft" />}
        action={<span className="text-xs text-text-muted">{steps.filter((s) => s.done).length} of {steps.length} done</span>} />
      <div className="grid gap-px bg-border sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <div key={s.title} className={`bg-card p-5 ${i === next ? 'bg-brand/5' : ''}`}>
            <div className="mb-2 flex items-center gap-2">
              {s.done ? <CheckCircle2 className="h-4 w-4 text-success" /> : <Circle className={`h-4 w-4 ${i === next ? 'text-brand-soft' : 'text-text-muted'}`} />}
              <span className="text-[13px] font-semibold text-text-primary">{i + 1}. {s.title}</span>
            </div>
            <p className="text-xs leading-relaxed text-text-secondary">{s.body}</p>
            {i === next && s.href && <Link href={s.href} className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-brand-soft hover:underline">Start <ArrowRight className="h-3 w-3" /></Link>}
          </div>
        ))}
      </div>
    </Card>
  )
}

export default function DashboardPage() {
  const router = useRouter()
  const role = useAppStore((s) => s.currentJobRole)
  const { data: metrics, isLoading: mLoading } = useMetrics(30000)
  const { data: activity, isLoading: aLoading } = useActivity(8, 30000)
  const { data: shortlist, isLoading: sLoading } = useShortlist(role?.id, 6)
  const { data: weekly } = useQuery<{ date: string; indexed: number }[]>({
    queryKey: ['dashboard', 'weekly'], queryFn: async () => (await api.get('/dashboard/weekly')).data,
  })
  const { data: predictions } = useQuery<Prediction[]>({
    queryKey: ['predictions'], queryFn: async () => (await api.get('/predictions')).data,
  })
  const { data: jobs } = useQuery<{ id: string }[]>({ queryKey: ['jobs'], queryFn: async () => (await api.get('/jobs')).data })

  const addedThisWeek = weekly?.reduce((n, d) => n + d.indexed, 0) ?? 0
  const top = predictions?.slice().sort((a, b) => b.confidence - a.confidence)[0]
  const isNew = !mLoading && metrics && (metrics.total_candidates === 0 || !jobs?.length || metrics.total_evaluations === 0)

  return (
    <>
      <AgentBanner />
      {isNew && <GetStarted hasRole={!!jobs?.length} hasCandidates={(metrics?.total_candidates ?? 0) > 0} hasReviewed={(metrics?.total_evaluations ?? 0) > 0} />}

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {mLoading || !metrics ? Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[132px] rounded-xl" />) : (
          <>
            <Stat label="Candidates in your pool" value={metrics.total_candidates.toLocaleString()} tone="info"
              icon={<Users className="h-4 w-4" />} sub={addedThisWeek ? <span className="text-success">+{addedThisWeek} this week</span> : 'Upload CVs to grow your pool'} />
            <Stat label="Top matches" value={metrics.high_score_matches} tone="brand" icon={<Star className="h-4 w-4" />}
              sub={`${metrics.shortlisted_count} waiting for your review`} />
            <Stat label="Outreach sent" value={metrics.outreach_sent} tone="success" icon={<Mail className="h-4 w-4" />}
              sub={metrics.outreach_sent ? <span>{metrics.outreach_replied} replied <span className="text-success">({pct(metrics.outreach_replied, metrics.outreach_sent)})</span></span> : 'No messages sent yet'} />
            <Stat label="Time to shortlist" value={durationLabel(metrics.avg_time_to_shortlist_hours)} tone="danger"
              icon={<Clock className="h-4 w-4" />} sub={metrics.avg_time_to_shortlist_hours === null ? 'Measured once someone is shortlisted' : 'Average, role created → shortlisted'} />
          </>
        )}
      </div>

      <div className="grid gap-4 xl:grid-cols-[3fr_2fr]">
        <Card className="overflow-hidden">
          <CardHeader title="ARIA Shortlist" subtitle={role?.title}
            action={role && <Link href="/discovery" className="text-xs font-semibold text-brand-soft hover:underline">All candidates →</Link>} />
          {!role ? (
            <Empty icon={<Briefcase className="h-5 w-5" />} title="No role yet"
              body="Create a role and ARIA will match and score your candidates against it." />
          ) : sLoading ? (
            <div className="space-y-2 p-5">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-12 rounded-lg" />)}</div>
          ) : !shortlist?.length ? (
            <Empty icon={<Upload className="h-5 w-5" />} title="No matches for this role yet"
              body="Add candidates to your pool. ARIA ranks them against this role automatically (candidates scoring 70+ appear here)."
              action={<Button onClick={() => router.push('/discovery?add=1')} icon={<Upload className="h-3.5 w-3.5" />}>Add candidates</Button>} />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead>
                  <tr className="border-b border-border bg-elevated/40">
                    {['#', 'Candidate', 'Match', 'Top skills', 'Status', ''].map((h, i) => (
                      <th key={i} className={`label-caps px-3 py-2.5 first:pl-5 ${h === 'Top skills' ? 'hidden 2xl:table-cell' : ''}`}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {shortlist.map((c) => {
                    const st = EVALUATION_STATUS[c.status] ?? { label: c.status, tone: 'neutral' as const }
                    return (
                      <tr key={c.evaluation_id} onClick={() => router.push(`/candidates/${c.candidate_id}`)}
                        className="cursor-pointer border-b border-border/60 transition-colors last:border-0 hover:bg-brand/5">
                        <td className="w-10 py-2.5 pl-5 pr-1 text-[13px] font-semibold text-text-muted">{c.rank}</td>
                        <td className="px-3 py-2.5">
                          <div className="flex min-w-[160px] items-center gap-2.5">
                            <Avatar name={c.candidate_name} size={30} />
                            <div className="min-w-0">
                              <p className="truncate text-[13px] font-semibold text-text-primary">{c.candidate_name}</p>
                              <p className="truncate text-[11px] text-text-muted">{[c.candidate_role, c.candidate_company].filter(Boolean).join(' @ ')}</p>
                            </div>
                          </div>
                        </td>
                        <td className="px-3 py-2.5"><ScoreRing score={c.overall_score} size={40} /></td>
                        <td className="hidden px-3 py-2.5 2xl:table-cell"><div className="flex gap-1">{c.candidate_skills.slice(0, 2).map((s) => <SkillPill key={s}>{s}</SkillPill>)}</div></td>
                        <td className="px-3 py-2.5"><Badge tone={st.tone}>{st.label}</Badge></td>
                        <td className="px-3 py-2.5 pr-5 text-right">
                          <Button size="sm" variant={c.status === 'shortlisted' ? 'primary' : 'secondary'}>{c.status === 'shortlisted' ? 'Review' : 'View'}</Button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          <div className="flex items-center gap-2 border-t border-border px-5 py-3 text-[11px] text-text-muted">
            <Brain className="h-3 w-3" /> Scored by the ARIA Evaluator. You make every decision.
          </div>
        </Card>

        <div className="flex flex-col gap-4">
          <Card className="overflow-hidden">
            <CardHeader title="ARIA Activity" action={<Link href="/agents" className="text-text-muted hover:text-text-primary" aria-label="Open agents"><Eye className="h-4 w-4" /></Link>} />
            {aLoading ? <div className="space-y-2 p-5">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-10 rounded-lg" />)}</div>
              : !activity?.length ? <Empty title="Nothing yet" body="Agent activity for your roles and candidates will appear here." />
                : activity.map((item, i) => {
                  const meta = agentMeta(item.agent)
                  return (
                    <div key={item.id} className="flex items-start gap-3 border-b border-border/60 px-5 py-3 last:border-0">
                      <div className="flex flex-col items-center gap-1 pt-1.5">
                        <span className={`h-2 w-2 rounded-full ${meta.dot}`} />
                        {i < activity.length - 1 && <span className="h-6 w-px bg-border" />}
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="text-[12.5px] leading-snug text-text-primary">
                          <span className={`font-semibold ${meta.text}`}>{item.agent}</span> · {item.message || item.action.replace(/_/g, ' ')}
                        </p>
                        <p className="mt-0.5 text-[11px] text-text-muted">{ago(item.created_at)}</p>
                      </div>
                    </div>
                  )
                })}
          </Card>

          <Card className="border-l-4 border-l-danger p-5">
            <div className="mb-2 flex items-center gap-2">
              <Zap className="h-4 w-4 text-danger" />
              <span className="text-sm font-bold text-danger">Hiring forecast</span>
              {top && <Badge tone="danger" className="ml-auto">{Math.round(top.confidence)}% confidence</Badge>}
            </div>
            {top ? (
              <>
                <p className="mb-3 text-[13px] leading-relaxed text-text-secondary">
                  You&apos;ll likely need a <span className="font-semibold text-text-primary">{top.role_title}</span> around{' '}
                  <span className="font-semibold text-text-primary">{top.predicted_month}</span>. {top.reasoning?.split('. ')[0]}.
                </p>
                <Button size="sm" variant="secondary" onClick={() => router.push('/predictions')}>See the evidence</Button>
              </>
            ) : (
              <p className="text-[13px] leading-relaxed text-text-secondary">
                Forecasts are built only from your own hiring history. They appear once you&apos;ve created at least 3 roles and
                some role repeats. <Link href="/predictions" className="font-semibold text-brand-soft hover:underline">How it works</Link>
              </p>
            )}
          </Card>
        </div>
      </div>
    </>
  )
}
