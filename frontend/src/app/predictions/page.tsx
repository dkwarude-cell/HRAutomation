'use client'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, LineChart, RefreshCw, Repeat, Sparkles, TrendingUp, X } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/useToast'
import { ago } from '@/lib/format'
import { apiError, Badge, Button, Callout, Card, CardHeader, Empty, PageHeader } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Prediction {
  id: string; role_title: string; department?: string | null; predicted_month: string; confidence: number
  signals: string[]; reasoning?: string | null; status: string; created_at: string
}
interface RunResult { predictions_created: number; status: string; message?: string | null; source?: string }

function confidenceClasses(c: number) {
  return c >= 75 ? { text: 'text-success', bar: 'bg-success' } : c >= 55 ? { text: 'text-info', bar: 'bg-info' } : { text: 'text-warning', bar: 'bg-warning' }
}

export default function PredictionsPage() {
  const qc = useQueryClient()
  const toast = useToast()
  const { data: preds, isLoading } = useQuery<Prediction[]>({ queryKey: ['predictions'], queryFn: async () => (await api.get('/predictions')).data })
  const { data: jobs } = useQuery<{ id: string }[]>({ queryKey: ['jobs'], queryFn: async () => (await api.get('/jobs')).data })

  const run = useMutation({
    mutationFn: async () => (await api.post<RunResult>('/agents/predictor/run', {})).data,
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ['predictions'] })
      if (r.status === 'insufficient_history' || r.predictions_created === 0) toast.info({ title: 'No new forecast', message: r.message || 'Nothing new to predict from your history yet.' })
      else toast.success({ title: `${r.predictions_created} new forecast${r.predictions_created === 1 ? '' : 's'}`, message: r.source === 'ai' ? 'Written by AI from your hiring signals.' : 'Calculated from your hiring history.' })
    },
    onError: (e) => toast.error({ title: 'Forecast failed', message: apiError(e) }),
  })
  const act = useMutation({
    mutationFn: async ({ id, action }: { id: string; action: 'confirm' | 'dismiss' }) => (await api.post(`/predictions/${id}/${action}`)).data,
    onSuccess: (_, v) => { qc.invalidateQueries({ queryKey: ['predictions'] }); toast.success(v.action === 'confirm' ? 'Marked as a real hiring need' : 'Dismissed') },
  })

  const jobCount = jobs?.length ?? 0
  const sorted = [...(preds ?? [])].sort((a, b) => b.confidence - a.confidence)

  return (
    <>
      <PageHeader title="Hiring Predictions" badge={<Badge tone="danger"><TrendingUp className="h-3 w-3" /> Predictor</Badge>}
        actions={<Button loading={run.isPending} onClick={() => run.mutate()} icon={<RefreshCw className="h-3.5 w-3.5" />}>Run forecast now</Button>} />

      <div className="grid gap-5 xl:grid-cols-[1fr_340px]">
        <div className="space-y-4">
          {isLoading ? Array.from({ length: 2 }).map((_, i) => <Skeleton key={i} className="h-48 rounded-xl" />) : !sorted.length ? (
            <Card>
              <Empty icon={<LineChart className="h-5 w-5" />} title="No forecasts yet"
                body={jobCount < 3
                  ? `Forecasts come only from your own hiring history. You have ${jobCount} role${jobCount === 1 ? '' : 's'}; ARIA needs at least 3, with some role opened more than once.`
                  : 'None of your roles has repeated yet, so there is no pattern to forecast from. Run the forecast again as you hire.'}
                action={<Button variant="secondary" loading={run.isPending} onClick={() => run.mutate()} icon={<Sparkles className="h-3.5 w-3.5" />}>Check again</Button>} />
            </Card>
          ) : sorted.map((p) => (
            <Card key={p.id} className="overflow-hidden">
              <div className="flex flex-wrap items-start gap-4 p-5">
                <div className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl bg-danger/10 text-danger"><TrendingUp className="h-5 w-5" /></div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-[15px] font-semibold text-text-primary">{p.role_title}</h3>
                    {p.department && <Badge>{p.department}</Badge>}
                    {p.status === 'confirmed' && <Badge tone="success"><Check className="h-3 w-3" /> Confirmed</Badge>}
                  </div>
                  <p className="mt-1 text-[13px] text-text-secondary">Likely needed around <span className="font-semibold text-text-primary">{p.predicted_month}</span></p>
                </div>
                <div className="text-right">
                  <p className={cn('num text-3xl font-extrabold leading-none', confidenceClasses(p.confidence).text)}>{Math.round(p.confidence)}%</p>
                  <p className="mt-1 text-[11px] text-text-muted">confidence</p>
                </div>
              </div>
              <div className="mx-5 h-1.5 overflow-hidden rounded-full bg-elevated">
                <div className={cn('h-full rounded-full', confidenceClasses(p.confidence).bar)} style={{ width: `${p.confidence}%` }} />
              </div>
              <div className="grid gap-5 p-5 md:grid-cols-2">
                <div>
                  <p className="label-caps mb-2">Evidence from your history</p>
                  <ul className="space-y-1.5">
                    {(p.signals ?? []).map((s, i) => (
                      <li key={i} className="flex gap-2 text-[12.5px] text-text-secondary"><Repeat className="mt-0.5 h-3 w-3 flex-shrink-0 text-text-muted" />{s}</li>
                    ))}
                  </ul>
                </div>
                {p.reasoning && <div><p className="label-caps mb-2">Why</p><p className="text-[12.5px] leading-relaxed text-text-secondary">{p.reasoning}</p></div>}
              </div>
              <div className="flex items-center gap-2 border-t border-border px-5 py-3">
                <span className="mr-auto text-[11px] text-text-muted">Forecast {ago(p.created_at)}</span>
                <Button size="sm" variant="ghost" onClick={() => act.mutate({ id: p.id, action: 'dismiss' })} icon={<X className="h-3 w-3" />}>Dismiss</Button>
                {p.status !== 'confirmed' && <Button size="sm" variant="secondary" onClick={() => act.mutate({ id: p.id, action: 'confirm' })} icon={<Check className="h-3 w-3" />}>This is a real need</Button>}
              </div>
            </Card>
          ))}
        </div>

        <div className="space-y-4">
          <Card className="overflow-hidden">
            <CardHeader title="How forecasts work" />
            <ol className="space-y-3 p-5 text-[12.5px] leading-relaxed text-text-secondary">
              {[
                ['Your history only', 'ARIA looks at the roles you created: which repeat, how often, and the usual gap between openings.'],
                ['Signals, not guesses', 'Each forecast lists the numbers it rests on. No invented trends or market data.'],
                ['Honest confidence', 'Confidence is capped at 60% until you have 10 roles, and rises when a role keeps repeating.'],
                ['AI when available', 'With an AI key, the model writes the forecast from the same signals and must cite them.'],
              ].map(([t, b], i) => (
                <li key={t} className="flex gap-3">
                  <span className="flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-full bg-brand/15 text-[10px] font-bold text-brand-soft">{i + 1}</span>
                  <span><span className="font-semibold text-text-primary">{t}.</span> {b}</span>
                </li>
              ))}
            </ol>
          </Card>
          <Callout tone="info" title="Runs daily">The Predictor also runs automatically once a day. Confirming or dismissing forecasts keeps this list relevant.</Callout>
        </div>
      </div>
    </>
  )
}
