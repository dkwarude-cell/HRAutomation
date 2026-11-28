'use client'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { BarChart3, Clock, Download, FileSpreadsheet, FileText, Mail, Percent, Users } from 'lucide-react'
import api from '@/lib/api'
import { useAppStore } from '@/store/useAppStore'
import { useMetrics } from '@/hooks/useDashboard'
import { useToast } from '@/hooks/useToast'
import { durationLabel, pct } from '@/lib/format'
import { apiError, Button, Card, CardHeader, Empty, PageHeader, Stat } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'

interface Funnel { candidates: number; scored: number; shortlisted: number; contacted: number; replied: number }
interface Day { date: string; indexed: number; scored: number; messages_sent: number; replies: number }
interface Bucket { score_range: string; count: number }

const axis = { fontSize: 11, fill: 'rgb(var(--text-3))' }
const tooltipStyle = { background: 'rgb(var(--card))', border: '1px solid rgb(var(--border))', borderRadius: 10, fontSize: 12, color: 'rgb(var(--text))' }

export default function AnalyticsPage() {
  const toast = useToast()
  const role = useAppStore((s) => s.currentJobRole)
  const [downloading, setDownloading] = useState<string | null>(null)
  const { data: m } = useMetrics(60000)
  const { data: funnel } = useQuery<Funnel>({ queryKey: ['dashboard', 'funnel'], queryFn: async () => (await api.get('/dashboard/funnel')).data })
  const { data: weekly } = useQuery<Day[]>({ queryKey: ['dashboard', 'weekly'], queryFn: async () => (await api.get('/dashboard/weekly')).data })
  const { data: dist } = useQuery<Bucket[]>({
    queryKey: ['dashboard', 'distribution', role?.id],
    queryFn: async () => (await api.get('/dashboard/score-distribution', { params: { job_role_id: role?.id } })).data,
  })

  const download = async (kind: 'shortlist' | 'pdf') => {
    if (!role) return
    setDownloading(kind)
    try {
      const res = await api.get(kind === 'pdf' ? '/analytics/export/pdf' : '/analytics/export/shortlist',
        { params: { job_role_id: role.id }, responseType: 'blob' })
      const ext = kind === 'pdf' ? 'pdf' : 'xlsx'
      const url = URL.createObjectURL(res.data as Blob)
      const a = Object.assign(document.createElement('a'), { href: url, download: `aria-${kind}-${role.title.replace(/\W+/g, '-').toLowerCase()}.${ext}` })
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      toast.error({ title: 'Download failed', message: apiError(e, 'The export could not be created') })
    } finally {
      setDownloading(null)
    }
  }

  const stages: [string, number, string][] = funnel ? [
    ['In your pool', funnel.candidates, 'bg-info'], ['Scored', funnel.scored, 'bg-brand'], ['Shortlisted', funnel.shortlisted, 'bg-brand-soft'],
    ['Contacted', funnel.contacted, 'bg-success'], ['Replied', funnel.replied, 'bg-warning'],
  ] : []
  const max = Math.max(1, ...stages.map((s) => s[1]))
  const days = (weekly ?? []).map((d) => ({ ...d, day: new Date(d.date + 'T00:00:00').toLocaleDateString(undefined, { weekday: 'short' }) }))
  const anyWeekly = days.some((d) => d.indexed || d.scored || d.messages_sent || d.replies)
  const anyDist = (dist ?? []).some((b) => b.count > 0)

  return (
    <>
      <PageHeader title="Analytics" actions={<>
        <Button variant="ghost" disabled={!role} loading={downloading === 'shortlist'} onClick={() => download('shortlist')} icon={<FileSpreadsheet className="h-3.5 w-3.5" />}>Shortlist (Excel)</Button>
        <Button variant="secondary" disabled={!role} loading={downloading === 'pdf'} onClick={() => download('pdf')} icon={<FileText className="h-3.5 w-3.5" />}>Hiring report (PDF)</Button>
      </>} />

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {!m ? Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-[132px] rounded-xl" />) : <>
          <Stat label="Time to shortlist" value={durationLabel(m.avg_time_to_shortlist_hours)} tone="danger" icon={<Clock className="h-4 w-4" />} sub="Average, role created → shortlisted" />
          <Stat label="Shortlist rate" value={funnel ? pct(funnel.shortlisted, funnel.scored) : '—'} tone="brand" icon={<Percent className="h-4 w-4" />} sub={funnel ? `${funnel.shortlisted} of ${funnel.scored} scored candidates` : ''} />
          <Stat label="Reply rate" value={pct(m.outreach_replied, m.outreach_sent)} tone="success" icon={<Mail className="h-4 w-4" />} sub={`${m.outreach_replied} of ${m.outreach_sent} messages`} />
          <Stat label="Talent pool" value={m.total_candidates.toLocaleString()} tone="info" icon={<Users className="h-4 w-4" />} sub={`${m.high_score_matches} scored 75 or higher`} />
        </>}
      </div>

      <div className="mb-5 grid gap-4 xl:grid-cols-2">
        <Card className="overflow-hidden">
          <CardHeader title="Hiring funnel" subtitle="all roles" />
          <div className="space-y-3 p-5">
            {!funnel ? <Skeleton className="h-40 rounded-lg" /> : stages.map(([label, value, color], i) => (
              <div key={label} className="flex items-center gap-3">
                <span className="w-28 flex-shrink-0 text-[12.5px] text-text-secondary">{label}</span>
                <div className="h-7 flex-1 overflow-hidden rounded-md bg-elevated">
                  {value > 0 && (
                    <div className={`flex h-full items-center rounded-md px-2 ${color}`} style={{ width: `${Math.max(6, (value / max) * 100)}%` }}>
                      <span className="text-[11px] font-bold text-white">{value}</span>
                    </div>
                  )}
                </div>
                <span className="w-16 flex-shrink-0 text-right text-[11px] text-text-muted">{i === 0 ? '' : pct(value, stages[i - 1][1])}</span>
              </div>
            ))}
            <p className="pt-1 text-[11px] text-text-muted">Percentages are the share carried over from the previous stage. Counted per candidate.</p>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <CardHeader title="Match score distribution" subtitle={role?.title ?? 'all roles'} />
          <div className="h-[260px] p-4">
            {!dist ? <Skeleton className="h-full rounded-lg" /> : !anyDist ? <Empty icon={<BarChart3 className="h-5 w-5" />} title="No scores yet" body="Scores appear once candidates are matched to this role." /> : (
              <ResponsiveContainer>
                <BarChart data={dist} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--border))" vertical={false} />
                  <XAxis dataKey="score_range" tick={axis} tickLine={false} axisLine={false} />
                  <YAxis allowDecimals={false} tick={axis} tickLine={false} axisLine={false} />
                  <Tooltip cursor={{ fill: 'rgb(var(--brand) / 0.08)' }} contentStyle={tooltipStyle} formatter={(v: number) => [v, 'candidates']} labelFormatter={(l) => `Score ${l}`} />
                  <Bar dataKey="count" fill="rgb(var(--brand))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>
      </div>

      <Card className="overflow-hidden">
        <CardHeader title="ARIA activity" subtitle="last 7 days" />
        <div className="h-[300px] p-4">
          {!weekly ? <Skeleton className="h-full rounded-lg" /> : !anyWeekly ? <Empty icon={<BarChart3 className="h-5 w-5" />} title="No activity in the last 7 days" /> : (
            <ResponsiveContainer>
              <BarChart data={days} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--border))" vertical={false} />
                <XAxis dataKey="day" tick={axis} tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} tick={axis} tickLine={false} axisLine={false} />
                <Tooltip cursor={{ fill: 'rgb(var(--brand) / 0.08)' }} contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12, color: 'rgb(var(--text-2))' }} iconType="circle" iconSize={8} />
                <Bar dataKey="indexed" name="Candidates added" fill="rgb(var(--info))" radius={[3, 3, 0, 0]} />
                <Bar dataKey="scored" name="Scored" fill="rgb(var(--brand))" radius={[3, 3, 0, 0]} />
                <Bar dataKey="messages_sent" name="Messages sent" fill="rgb(var(--success))" radius={[3, 3, 0, 0]} />
                <Bar dataKey="replies" name="Replies" fill="rgb(var(--warning))" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </Card>
      <p className="mt-3 flex items-center gap-1.5 text-[11px] text-text-muted"><Download className="h-3 w-3" /> Exports cover the role selected at the top of the page.</p>
    </>
  )
}
