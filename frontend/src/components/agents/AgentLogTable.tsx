'use client'
import { getAgentColor } from '@/lib/utils'
import { formatDistanceToNow, parseISO } from 'date-fns'

interface LogEntry {
  id: string
  agent_name: string
  action: string
  status: string
  message?: string
  duration_ms?: number
  created_at: string
}

interface AgentLogTableProps {
  logs: LogEntry[]
  loading?: boolean
}

export default function AgentLogTable({ logs, loading }: AgentLogTableProps) {
  const formatTime = (ts: string) => {
    try {
      return formatDistanceToNow(parseISO(ts), { addSuffix: true })
    } catch {
      return ts
    }
  }

  return (
    <div className="bg-card border border-border rounded-xl overflow-hidden">
      <div className="px-5 py-4 border-b border-border flex items-center justify-between">
        <h3 className="text-text-primary font-semibold">Communication Log</h3>
        <span className="text-text-muted text-xs font-mono">{logs.length} entries</span>
      </div>
      <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-card">
            <tr className="text-text-muted text-xs border-b border-border">
              <th className="text-left px-5 py-3 font-medium">Agent</th>
              <th className="text-left px-4 py-3 font-medium">Action</th>
              <th className="text-left px-4 py-3 font-medium">Status</th>
              <th className="text-left px-4 py-3 font-medium">Message</th>
              <th className="text-right px-4 py-3 font-medium">Duration</th>
              <th className="text-right px-5 py-3 font-medium">Time</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              [...Array(8)].map((_, i) => (
                <tr key={i} className="border-b border-border/50">
                  {[...Array(6)].map((_, j) => (
                    <td key={j} className="px-5 py-3">
                      <div className="h-4 bg-elevated rounded animate-pulse" />
                    </td>
                  ))}
                </tr>
              ))
            ) : logs.length === 0 ? (
              <tr>
                <td colSpan={6} className="text-center py-8 text-text-muted text-sm">
                  No logs yet
                </td>
              </tr>
            ) : (
              logs.map((log) => {
                const color = getAgentColor(log.agent_name)
                return (
                  <tr key={log.id} className="border-b border-border/30 hover:bg-elevated/30 transition-colors">
                    <td className="px-5 py-3">
                      <span className="font-mono text-xs font-bold" style={{ color }}>
                        {log.agent_name}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className="font-mono text-xs text-text-secondary">{log.action}</span>
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`text-xs px-2 py-0.5 rounded font-medium ${
                          log.status === 'success'
                            ? 'bg-green-400/10 text-green-400'
                            : log.status === 'error'
                            ? 'bg-red-400/10 text-red-400'
                            : 'bg-yellow-400/10 text-yellow-400'
                        }`}
                      >
                        {log.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 max-w-[300px]">
                      <span className="text-text-muted text-xs truncate block">{log.message || '—'}</span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <span className="font-mono text-xs text-text-muted">
                        {log.duration_ms ? `${log.duration_ms}ms` : '—'}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-right">
                      <span className="text-text-muted text-xs">{formatTime(log.created_at)}</span>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
