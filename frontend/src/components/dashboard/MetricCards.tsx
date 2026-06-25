'use client'
import { Users, Target, Mail, Clock } from 'lucide-react'
import { Metrics } from '@/hooks/useDashboard'

interface MetricCardsProps {
  metrics?: Metrics
  loading?: boolean
}

interface CardProps {
  title: string
  value: string | number
  sub?: string
  icon: React.ReactNode
  color: string
  loading?: boolean
}

function MetricCard({ title, value, sub, icon, color, loading }: CardProps) {
  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-start justify-between mb-4">
        <p className="text-text-secondary text-sm font-medium">{title}</p>
        <div
          className="w-9 h-9 rounded-lg flex items-center justify-center"
          style={{ backgroundColor: `${color}20` }}
        >
          <span style={{ color }}>{icon}</span>
        </div>
      </div>
      {loading ? (
        <div className="h-8 w-20 bg-elevated rounded animate-pulse"></div>
      ) : (
        <>
          <p className="text-text-primary text-3xl font-bold tracking-tight">{value}</p>
          {sub && <p className="text-text-muted text-xs mt-1">{sub}</p>}
        </>
      )}
    </div>
  )
}

export default function MetricCards({ metrics, loading }: MetricCardsProps) {
  const openRate = metrics
    ? metrics.outreach_sent > 0
      ? Math.round((metrics.outreach_opened / metrics.outreach_sent) * 100)
      : 0
    : 0

  return (
    <div className="grid grid-cols-4 gap-4">
      <MetricCard
        title="Candidates Indexed"
        value={metrics?.total_candidates ?? 0}
        sub={`${metrics?.total_evaluations ?? 0} evaluated by ARIA`}
        icon={<Users className="w-5 h-5" />}
        color="#22D3EE"
        loading={loading}
      />
      <MetricCard
        title="High-Score Matches"
        value={metrics?.high_score_matches ?? 0}
        sub={`${metrics?.shortlisted_count ?? 0} shortlisted`}
        icon={<Target className="w-5 h-5" />}
        color="#7C3AED"
        loading={loading}
      />
      <MetricCard
        title="Outreach Sent"
        value={metrics?.outreach_sent ?? 0}
        sub={`${openRate}% open rate · ${metrics?.outreach_replied ?? 0} replies`}
        icon={<Mail className="w-5 h-5" />}
        color="#EC4899"
        loading={loading}
      />
      <MetricCard
        title="Avg. Time to Shortlist"
        value={`${metrics?.avg_time_to_shortlist_hours ?? 0}h`}
        sub="vs 48h manual average"
        icon={<Clock className="w-5 h-5" />}
        color="#4ADE80"
        loading={loading}
      />
    </div>
  )
}
