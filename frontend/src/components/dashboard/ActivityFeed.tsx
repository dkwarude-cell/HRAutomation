'use client'
import { ActivityItem } from '@/hooks/useDashboard'
import { getAgentColor } from '@/lib/utils'

interface ActivityFeedProps {
  items: ActivityItem[]
  loading?: boolean
}

export default function ActivityFeed({ items, loading }: ActivityFeedProps) {
  if (loading) {
    return (
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-text-primary font-semibold mb-4">Agent Activity</h3>
        <div className="space-y-3">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="flex items-start gap-3">
              <div className="w-2 h-2 rounded-full bg-elevated mt-1.5 flex-shrink-0" />
              <div className="flex-1">
                <div className="h-4 bg-elevated rounded w-3/4 mb-1 animate-pulse" />
                <div className="h-3 bg-elevated rounded w-1/2 animate-pulse" />
              </div>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-text-primary font-semibold">Agent Activity</h3>
        <span className="text-text-muted text-xs">Live feed</span>
      </div>
      <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1">
        {items.map((item) => {
          const color = getAgentColor(item.agent)
          return (
            <div key={item.id} className="flex items-start gap-3 group">
              <div
                className="w-2 h-2 rounded-full mt-1.5 flex-shrink-0"
                style={{ backgroundColor: color }}
              />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-semibold" style={{ color }}>
                    {item.agent}
                  </span>
                  <span className="text-text-muted text-[10px]">{item.action}</span>
                  <span
                    className={`text-[10px] px-1.5 py-0.5 rounded ml-auto flex-shrink-0 ${
                      item.status === 'success'
                        ? 'bg-green-400/10 text-green-400'
                        : item.status === 'error'
                        ? 'bg-red-400/10 text-red-400'
                        : 'bg-yellow-400/10 text-yellow-400'
                    }`}
                  >
                    {item.status}
                  </span>
                </div>
                {item.message && (
                  <p className="text-text-muted text-xs mt-0.5 truncate">{item.message}</p>
                )}
                <p className="text-text-muted text-[10px] mt-0.5">{item.time_ago}</p>
              </div>
            </div>
          )
        })}
        {items.length === 0 && (
          <div className="text-center py-6 text-text-muted text-sm">
            No agent activity yet
          </div>
        )}
      </div>
    </div>
  )
}
