'use client'
import { Play, CheckCircle, AlertCircle, Clock } from 'lucide-react'
import { AgentStatus } from '@/store/useAppStore'
import { getAgentColor } from '@/lib/utils'

interface AgentCardProps {
  name: string
  description: string
  metric: string
  metricLabel: string
  status?: AgentStatus
  onTrigger?: () => void
  triggering?: boolean
  logs?: string[]
}

const AGENT_ICONS: Record<string, string> = {
  Scout: '🔍',
  Evaluator: '⚖️',
  Engager: '✉️',
  Predictor: '🔮',
}

export default function AgentCard({
  name,
  description,
  metric,
  metricLabel,
  status,
  onTrigger,
  triggering,
  logs = [],
}: AgentCardProps) {
  const color = getAgentColor(name)
  const successRate = status?.success_rate ?? 0

  return (
    <div
      className="bg-card border border-border rounded-xl p-5 flex flex-col gap-4"
      style={{ borderTopColor: color, borderTopWidth: 2 }}
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-xl flex items-center justify-center text-xl"
            style={{ backgroundColor: `${color}20` }}
          >
            {AGENT_ICONS[name]}
          </div>
          <div>
            <p className="text-text-primary font-semibold">{name}</p>
            <p className="text-text-muted text-xs">{description}</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }}></span>
          <span className="text-text-muted text-xs">{status ? 'idle' : 'ready'}</span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <div className="bg-elevated rounded-lg p-3">
          <p className="text-text-primary text-2xl font-bold">{metric}</p>
          <p className="text-text-muted text-xs mt-0.5">{metricLabel}</p>
        </div>
        <div className="bg-elevated rounded-lg p-3">
          <p className="text-text-primary text-2xl font-bold">
            {successRate > 0 ? `${Math.round(successRate)}%` : '—'}
          </p>
          <p className="text-text-muted text-xs mt-0.5">success rate</p>
        </div>
      </div>

      {logs.length > 0 && (
        <div className="bg-background/50 rounded-lg p-3 space-y-1 max-h-24 overflow-y-auto">
          {logs.map((log, i) => (
            <p key={i} className="text-text-muted text-[10px] font-mono truncate">
              {log}
            </p>
          ))}
        </div>
      )}

      {onTrigger && (
        <button
          onClick={onTrigger}
          disabled={triggering}
          className="w-full flex items-center justify-center gap-2 py-2 rounded-lg text-sm font-medium transition-all"
          style={{
            backgroundColor: triggering ? `${color}20` : `${color}30`,
            color,
            borderWidth: 1,
            borderColor: `${color}50`,
          }}
        >
          {triggering ? (
            <>
              <Clock className="w-4 h-4 animate-spin" />
              Running...
            </>
          ) : (
            <>
              <Play className="w-4 h-4" />
              Run {name}
            </>
          )}
        </button>
      )}
    </div>
  )
}
