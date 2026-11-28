'use client'
import { useState, useEffect, useRef } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import api from '@/lib/api'
import { getToken } from '@/lib/auth'
import AgentCard from '@/components/agents/AgentCard'
import AgentLogTable from '@/components/agents/AgentLogTable'
import { useAppStore } from '@/store/useAppStore'
import { useAgentStatus } from '@/hooks/useAgentStatus'

interface LogEntry {
  id: string
  agent_name: string
  action: string
  status: string
  message?: string
  duration_ms?: number
  created_at: string
  details?: Record<string, unknown>
}

const AGENT_DESCRIPTIONS: Record<string, string> = {
  Scout: 'Indexes candidates, generates embeddings, runs vector similarity search',
  Evaluator: 'Scores candidates via LLM + vector similarity, populates shortlist',
  Engager: 'Drafts personalized outreach messages using Claude 3 Haiku',
  Predictor: 'Forecasts future hiring needs from team growth patterns',
}

export default function AgentsPage() {
  const { data: statuses } = useAgentStatus()
  const agentStatuses = useAppStore((s) => s.agentStatuses)
  const currentJobRole = useAppStore((s) => s.currentJobRole)
  const queryClient = useQueryClient()
  const [triggering, setTriggering] = useState<Record<string, boolean>>({})
  const [liveLog, setLiveLog] = useState<string[]>([])
  const wsRef = useRef<WebSocket | null>(null)

  const { data: logs, isLoading: logsLoading } = useQuery<LogEntry[]>({
    queryKey: ['agent-logs'],
    queryFn: async () => {
      const res = await api.get('/agents/logs?limit=50')
      return res.data
    },
    refetchInterval: 10000,
  })

  useEffect(() => {
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
    const wsUrl = apiUrl.replace('http', 'ws').replace('/api/v1', '') + '/api/v1/agents/ws/agent-events?token=' + encodeURIComponent(getToken() || '')
    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (data.type === 'agent_log') {
            setLiveLog((prev) => [
              `[${data.agent}] ${data.action}: ${data.message || ''}`,
              ...prev.slice(0, 19),
            ])
            queryClient.invalidateQueries({ queryKey: ['agent-logs'] })
          }
        } catch {
          // ignore
        }
      }
    } catch {
      // no websocket
    }
    return () => wsRef.current?.close()
  }, [queryClient])

  const runAgent = async (agentName: string) => {
    if (!currentJobRole) {
      alert('Please select a job role first')
      return
    }
    setTriggering((prev) => ({ ...prev, [agentName]: true }))
    try {
      const endpoint = `/agents/${agentName.toLowerCase()}/run`
      await api.post(endpoint, {
        job_role_id: currentJobRole.id,
        recruiter_id: undefined,
      })
      setLiveLog((prev) => [
        `[${agentName}] Triggered manually for: ${currentJobRole.title}`,
        ...prev.slice(0, 19),
      ])
      queryClient.invalidateQueries({ queryKey: ['agent-logs'] })
    } catch (err: any) {
      setLiveLog((prev) => [
        `[${agentName}] ERROR: ${err.response?.data?.detail || err.message}`,
        ...prev.slice(0, 19),
      ])
    } finally {
      setTriggering((prev) => ({ ...prev, [agentName]: false }))
    }
  }

  const runPredictor = async () => {
    setTriggering((prev) => ({ ...prev, Predictor: true }))
    try {
      await api.post('/agents/predictor/run', {})
      setLiveLog((prev) => ['[Predictor] Triggered — analyzing hiring patterns', ...prev.slice(0, 19)])
      queryClient.invalidateQueries({ queryKey: ['agent-logs'] })
    } catch (err: any) {
      setLiveLog((prev) => [`[Predictor] ERROR: ${err.message}`, ...prev.slice(0, 19)])
    } finally {
      setTriggering((prev) => ({ ...prev, Predictor: false }))
    }
  }

  const getStatus = (name: string) => agentStatuses.find((s) => s.name === name)

  const scoutLogs = logs?.filter((l) => l.agent_name === 'Scout').map((l) => l.message || l.action).filter(Boolean).slice(0, 3) as string[]
  const evalLogs = logs?.filter((l) => l.agent_name === 'Evaluator').map((l) => l.message || l.action).filter(Boolean).slice(0, 3) as string[]
  const engagerLogs = logs?.filter((l) => l.agent_name === 'Engager').map((l) => l.message || l.action).filter(Boolean).slice(0, 3) as string[]
  const predictorLogs = logs?.filter((l) => l.agent_name === 'Predictor').map((l) => l.message || l.action).filter(Boolean).slice(0, 3) as string[]

  const scoutStatus = getStatus('Scout')
  const evalStatus = getStatus('Evaluator')
  const engagerStatus = getStatus('Engager')
  const predictorStatus = getStatus('Predictor')

  return (
    <div className="space-y-5 max-w-[1200px]">
      {!currentJobRole && (
        <div className="bg-yellow-500/10 border border-yellow-500/30 rounded-xl px-5 py-3 text-yellow-400 text-sm">
          No job role selected. Select one from the dropdown in the top bar to trigger agents.
        </div>
      )}

      <div className="grid grid-cols-2 gap-4">
        <AgentCard
          name="Scout"
          description={AGENT_DESCRIPTIONS.Scout}
          metric={String(scoutStatus?.total_runs || 0)}
          metricLabel="total runs"
          status={scoutStatus}
          onTrigger={() => runAgent('Scout')}
          triggering={triggering.Scout}
          logs={scoutLogs}
        />
        <AgentCard
          name="Evaluator"
          description={AGENT_DESCRIPTIONS.Evaluator}
          metric={String(evalStatus?.total_runs || 0)}
          metricLabel="total runs"
          status={evalStatus}
          onTrigger={() => runAgent('Evaluator')}
          triggering={triggering.Evaluator}
          logs={evalLogs}
        />
        <AgentCard
          name="Engager"
          description={AGENT_DESCRIPTIONS.Engager}
          metric={String(engagerStatus?.total_runs || 0)}
          metricLabel="total runs"
          status={engagerStatus}
          logs={engagerLogs}
        />
        <AgentCard
          name="Predictor"
          description={AGENT_DESCRIPTIONS.Predictor}
          metric={String(predictorStatus?.total_runs || 0)}
          metricLabel="total runs"
          status={predictorStatus}
          onTrigger={runPredictor}
          triggering={triggering.Predictor}
          logs={predictorLogs}
        />
      </div>

      {liveLog.length > 0 && (
        <div className="bg-card border border-border rounded-xl p-4">
          <p className="text-text-muted text-xs font-semibold mb-2 font-mono">LIVE STREAM</p>
          <div className="space-y-1">
            {liveLog.map((line, i) => (
              <p key={i} className="text-xs font-mono text-text-secondary">{line}</p>
            ))}
          </div>
        </div>
      )}

      <AgentLogTable logs={logs || []} loading={logsLoading} />
    </div>
  )
}
