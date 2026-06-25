'use client'
import { useAppStore } from '@/store/useAppStore'
import { useMetrics, useActivity, useShortlist } from '@/hooks/useDashboard'
import ARIAStatusBanner from '@/components/dashboard/ARIAStatusBanner'
import MetricCards from '@/components/dashboard/MetricCards'
import ShortlistTable from '@/components/dashboard/ShortlistTable'
import ActivityFeed from '@/components/dashboard/ActivityFeed'
import { TrendingUp, AlertTriangle } from 'lucide-react'

export default function DashboardPage() {
  const currentJobRole = useAppStore((s) => s.currentJobRole)
  const { data: metrics, isLoading: metricsLoading } = useMetrics(30000)
  const { data: activity, isLoading: activityLoading } = useActivity(20, 30000)
  const { data: shortlist, isLoading: shortlistLoading } = useShortlist(
    currentJobRole?.id,
    5
  )

  return (
    <div className="space-y-5 max-w-[1400px]">
      <ARIAStatusBanner />
      <MetricCards metrics={metrics} loading={metricsLoading} />

      <div className="grid grid-cols-[1fr_320px] gap-5">
        <div className="space-y-5">
          <ShortlistTable items={shortlist || []} loading={shortlistLoading} />

          <div className="bg-card border border-yellow-500/30 rounded-xl p-5">
            <div className="flex items-start gap-3">
              <div className="w-9 h-9 rounded-lg bg-yellow-500/20 flex items-center justify-center flex-shrink-0">
                <TrendingUp className="w-5 h-5 text-yellow-400" />
              </div>
              <div>
                <div className="flex items-center gap-2 mb-1">
                  <p className="text-text-primary font-semibold text-sm">Hiring Forecast Alert</p>
                  <span className="text-[10px] bg-yellow-500/20 text-yellow-400 px-2 py-0.5 rounded font-medium">
                    87% confidence
                  </span>
                </div>
                <p className="text-text-secondary text-sm">
                  ARIA predicts a <strong className="text-text-primary">Senior DevOps Engineer</strong> hire
                  will be needed by <strong className="text-text-primary">August 2026</strong>.
                  Based on your current backend scaling rate, infrastructure capacity will be a bottleneck.
                </p>
                <a href="/predictions" className="text-purple-400 text-xs mt-2 inline-block hover:text-purple-300">
                  View all predictions →
                </a>
              </div>
            </div>
          </div>
        </div>

        <ActivityFeed items={activity || []} loading={activityLoading} />
      </div>
    </div>
  )
}
