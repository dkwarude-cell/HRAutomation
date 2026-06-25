'use client'
import { useAppStore } from '@/store/useAppStore'
import { getAgentColor } from '@/lib/utils'
import { Zap } from 'lucide-react'

const AGENT_NAMES = ['Scout', 'Evaluator', 'Engager', 'Predictor']

export default function ARIAStatusBanner() {
  const agentStatuses = useAppStore((s) => s.agentStatuses)

  const getStatus = (name: string) => {
    return agentStatuses.find((a) => a.name === name)
  }

  return (
    <div className="bg-card border border-purple-600/30 rounded-xl p-4 border-l-4 border-l-purple-600">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-purple-500"></span>
            </span>
            <span className="text-purple-300 font-semibold text-sm">ARIA Active</span>
          </div>
          <span className="text-text-muted text-sm">—</span>
          <span className="text-text-secondary text-sm">4 agents monitoring your pipeline</span>
        </div>
        <div className="flex items-center gap-2">
          <Zap className="w-4 h-4 text-purple-400" />
          <span className="text-text-muted text-xs">Auto-running every 6h</span>
        </div>
      </div>
      <div className="flex items-center gap-3 mt-3">
        {AGENT_NAMES.map((name) => {
          const status = getStatus(name)
          const color = getAgentColor(name)
          return (
            <div
              key={name}
              className="flex items-center gap-1.5 bg-elevated border border-border px-3 py-1.5 rounded-lg"
            >
              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: color }}></span>
              <span className="text-text-secondary text-xs font-medium">{name}</span>
              <span className="text-text-muted text-[10px]">
                {status?.total_runs ? `${status.total_runs} runs` : 'ready'}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
