'use client'
import { Fragment, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowRight, Brain, CheckCircle2, Cpu, MessageCircle, Play, Radio, TrendingUp, UserCheck, XCircle, Zap } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/useToast'
import { useAppStore } from '@/store/useAppStore'
import { ago, agentMeta } from '@/lib/format'
import { apiError, Badge, Button, Card, CardHeader, Empty, PageHeader, Segmented } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Log { id: string; agent_name: string; action: string; status: string; message?: string | null; duration_ms?: number | null; created_at: string }
interface Weights { weights: Record<string, number>; default: Record<string, number>; recalibrated: boolean; rejections: number; rejections_needed: number; rejections_by_dimension: Record<string, number> }

const ICONS: Record<string, typeof Radio> = { Scout: Radio, Evaluator: Brain, Engager: MessageCircle, Predictor: Zap }
const ICON_BOX: Record<string, string> = {
  Scout: 'border-info/30 bg-info/10', Evaluator: 'border-brand/30 bg-brand/10',
  Engager: 'border-success/30 bg-success/10', Predictor: 'border-danger/30 bg-danger/10',
}
const DIM_LABELS: Record<string, string> = { technical: 'Technical skills', experience: 'Experience', culture: 'Working style', assessment: 'Assessment', availability: 'Availability' }

export default function AgentsPage() {
  const qc = useQueryClient()
  const toast = useToast()
  const role = useAppStore((s) => s.currentJobRole)
  const statuses = useAppStore((s) => s.agentStatuses)
  const [filter, setFilter] = useState<'all' | 'Scout' | 'Evaluator' | 'Engager' | 'Predictor'>('all')

  const { data: logs, isLoading } = useQuery<Log[]>({
    queryKey: ['agents', 'logs', filter],
    queryFn: async () => (await api.get('/agents/logs', { params: { limit: 60, agent_name: filter === 'all' ? undefined : filter } })).data,
    refetchInterval: 15000,
  })
  const { data: w } = useQuery<Weights>({ queryKey: ['weights', role?.id], enabled: !!role, queryFn: async () => (await api.get(`/jobs/${role!.id}/weights`)).data })

  const match = useMutation({
    mutationFn: async () => (await api.post(`/jobs/${role!.id}/match`)).data,
    onSuccess: () => { toast.success({ title: 'Scout and Evaluator started', message: `Matching your pool against ${role!.title}.` }); setTimeout(() => qc.invalidateQueries({ queryKey: ['agents'] }), 6000) },
    onError: (e) => toast.error({ title: 'Could not start', message: apiError(e) }),
  })
  const predict = useMutation({
    mutationFn: async () => (await api.post('/agents/predictor/run', {})).data,
    onSuccess: (r: { message?: string; predictions_created: number }) => { toast.info({ title: 'Predictor finished', message: r.message || `${r.predictions_created} new forecast(s).` }); qc.invalidateQueries({ queryKey: ['agents'] }) },
    onError: (e) => toast.error({ title: 'Predictor failed', message: apiError(e) }),
  })

  const actions: Record<string, { label: string; run?: () => void; busy?: boolean; disabled?: boolean; note?: string }> = {
    Scout: { label: 'Match now', run: () => match.mutate(), busy: match.isPending, disabled: !role, note: role ? `for ${role.title}` : 'Create a role first' },
    Evaluator: { label: 'Score now', run: () => match.mutate(), busy: match.isPending, disabled: !role, note: 'runs after Scout' },
    Engager: { label: 'Runs on approval', note: 'drafts a message when you approve' },
    Predictor: { label: 'Forecast now', run: () => predict.mutate(), busy: predict.isPending, note: 'also runs daily' },
  }

  const flow = [
    { icon: Radio, label: 'Scout', sub: 'finds matches', tone: 'text-info bg-info/10 border-info/30' },
    { icon: Brain, label: 'Evaluator', sub: 'scores 5 dimensions', tone: 'text-brand-soft bg-brand/10 border-brand/30' },
    { icon: UserCheck, label: 'You review', sub: 'approve or reject', tone: 'text-text-primary bg-elevated border-border-strong' },
    { icon: MessageCircle, label: 'Engager', sub: 'drafts outreach', tone: 'text-success bg-success/10 border-success/30' },
    { icon: CheckCircle2, label: 'You send', sub: 'and record replies', tone: 'text-text-primary bg-elevated border-border-strong' },
  ]

  return (
    <>
      <PageHeader title="Agents" badge={<Badge tone="brand"><Cpu className="h-3 w-3" /> 4 agents</Badge>} />

      <Card className="mb-5 p-5">
        <p className="mb-4 text-[13px] font-semibold text-text-primary">How ARIA works for each role <span className="font-normal text-text-muted">· people decide at every step marked &ldquo;You&rdquo;</span></p>
        <div className="flex flex-wrap items-center gap-2">
          {flow.map((s, i) => (
            <Fragment key={s.label}>
              <div className={cn('flex min-w-[150px] flex-1 items-center gap-2.5 rounded-xl border px-3 py-2.5', s.tone)}>
                <s.icon className="h-4 w-4 flex-shrink-0" />
                <div className="leading-tight"><p className="text-[13px] font-semibold">{s.label}</p><p className="text-[11px] text-text-muted">{s.sub}</p></div>
              </div>
              {i < flow.length - 1 && <ArrowRight className="h-4 w-4 flex-shrink-0 text-border-strong" />}
            </Fragment>
          ))}
        </div>
        <p className="mt-3 flex items-center gap-1.5 text-[11px] text-text-muted"><TrendingUp className="h-3 w-3 text-danger" /> The Predictor runs separately, once a day, on your hiring history.</p>
      </Card>

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {['Scout', 'Evaluator', 'Engager', 'Predictor'].map((name) => {
          const s = statuses.find((x) => x.name === name)
          const meta = agentMeta(name)
          const Icon = ICONS[name]
          const a = actions[name]
          return (
            <Card key={name} className="flex flex-col p-5">
              <div className="mb-3 flex items-center gap-3">
                <div className={cn('flex h-10 w-10 items-center justify-center rounded-xl border', ICON_BOX[name], meta.text)}><Icon className="h-5 w-5" /></div>
                <div><p className="text-sm font-semibold text-text-primary">{name}</p><p className="text-[11px] text-text-muted">{meta.blurb}</p></div>
              </div>
              <div className="mb-4 grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-elevated py-2"><p className="num text-lg font-bold text-text-primary">{s?.total_runs ?? 0}</p><p className="text-[10px] text-text-muted">runs</p></div>
                <div className="rounded-lg bg-elevated py-2"><p className="num text-lg font-bold text-text-primary">{s?.total_runs ? `${Math.round(s.success_rate)}%` : '—'}</p><p className="text-[10px] text-text-muted">success</p></div>
                <div className="rounded-lg bg-elevated py-2"><p className="truncate px-1 text-[12px] font-semibold leading-7 text-text-primary">{s?.last_run ? ago(s.last_run).replace(' ago', '') : '—'}</p><p className="text-[10px] text-text-muted">last run</p></div>
              </div>
              <div className="mt-auto">
                {a.run ? <Button size="sm" variant="secondary" className="w-full" loading={a.busy} disabled={a.disabled} onClick={a.run} icon={<Play className="h-3 w-3" />}>{a.label}</Button>
                  : <div className="rounded-lg border border-dashed border-border py-1.5 text-center text-xs text-text-muted">{a.label}</div>}
                {a.note && <p className="mt-1.5 text-center text-[10px] text-text-muted">{a.note}</p>}
              </div>
            </Card>
          )
        })}
      </div>

      <div className="grid gap-5 xl:grid-cols-[360px_1fr]">
        <Card className="h-fit overflow-hidden">
          <CardHeader title="Evaluator weights" subtitle={role?.title} icon={<Brain className="h-4 w-4 text-brand-soft" />} />
          {!role ? <Empty title="No role selected" body="Weights are learned per role." /> : !w ? <div className="p-5"><Skeleton className="h-48 rounded-lg" /></div> : (
            <div className="space-y-3 p-5">
              {Object.keys(DIM_LABELS).map((k) => {
                const cur = (w.weights[k] ?? 0) * 100, def = (w.default[k] ?? 0) * 100
                const diff = Math.round(cur - def)
                return (
                  <div key={k}>
                    <div className="mb-1 flex items-center justify-between text-[12px]">
                      <span className="text-text-secondary">{DIM_LABELS[k]}{w.rejections_by_dimension[k] ? <span className="text-text-muted"> · flagged {w.rejections_by_dimension[k]}×</span> : null}</span>
                      <span className="font-semibold text-text-primary">{Math.round(cur)}%{diff !== 0 && <span className={diff < 0 ? 'text-danger' : 'text-success'}> ({diff > 0 ? '+' : ''}{diff})</span>}</span>
                    </div>
                    <div className="relative h-2 overflow-hidden rounded-full bg-elevated">
                      <div className="h-full rounded-full bg-brand" style={{ width: `${cur}%` }} />
                      <div className="absolute top-0 h-full w-0.5 bg-text-muted" style={{ left: `${def}%` }} title={`Default ${Math.round(def)}%`} />
                    </div>
                  </div>
                )
              })}
              <div className="rounded-lg bg-elevated p-3 text-[12px] leading-relaxed text-text-secondary">
                {w.recalibrated ? <><span className="font-semibold text-success">Adapted to your feedback.</span> The grey marks show the starting weights.</>
                  : <>Starting weights. <span className="font-semibold text-text-primary">{w.rejections} of {w.rejections_needed}</span> rejections with reasons recorded; after {w.rejections_needed}, ARIA reduces the weight of dimensions that keep causing poor matches.</>}
              </div>
            </div>
          )}
        </Card>

        <Card className="overflow-hidden">
          <CardHeader title="Activity log" action={<Segmented value={filter} onChange={setFilter} options={[
            { value: 'all', label: 'All' }, { value: 'Scout', label: 'Scout' }, { value: 'Evaluator', label: 'Evaluator' },
            { value: 'Engager', label: 'Engager' }, { value: 'Predictor', label: 'Predictor' }]} />} />
          {isLoading ? <div className="space-y-2 p-5">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-9 rounded-lg" />)}</div>
            : !logs?.length ? <Empty title="No activity yet" body="Create a role or add candidates and the agents start working." /> : (
              <div className="max-h-[520px] overflow-y-auto">
                <table className="w-full text-left">
                  <thead className="sticky top-0 bg-card"><tr className="border-b border-border">{['When', 'Agent', 'What happened', 'Status', 'Took'].map((h) => <th key={h} className="label-caps px-4 py-2.5 first:pl-5">{h}</th>)}</tr></thead>
                  <tbody>
                    {logs.map((l) => {
                      const meta = agentMeta(l.agent_name)
                      return (
                        <tr key={l.id} className="border-b border-border/60 last:border-0">
                          <td className="whitespace-nowrap py-2.5 pl-5 pr-4 text-[11px] text-text-muted">{ago(l.created_at)}</td>
                          <td className="px-4 py-2.5"><span className={cn('flex items-center gap-1.5 text-[12px] font-semibold', meta.text)}><span className={cn('h-1.5 w-1.5 rounded-full', meta.dot)} />{l.agent_name}</span></td>
                          <td className="px-4 py-2.5 text-[12.5px] text-text-secondary">{l.message || l.action.replace(/_/g, ' ')}</td>
                          <td className="px-4 py-2.5">{l.status === 'success' ? <Badge tone="success">ok</Badge> : l.status === 'error' ? <Badge tone="critical"><XCircle className="h-3 w-3" /> error</Badge> : <Badge>{l.status}</Badge>}</td>
                          <td className="whitespace-nowrap px-4 py-2.5 pr-5 text-[11px] text-text-muted">{l.duration_ms ? `${(l.duration_ms / 1000).toFixed(1)}s` : '—'}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
        </Card>
      </div>
    </>
  )
}
