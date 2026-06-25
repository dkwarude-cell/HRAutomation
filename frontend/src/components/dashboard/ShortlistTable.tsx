'use client'
import { useRouter } from 'next/navigation'
import { CheckCircle, XCircle, Eye } from 'lucide-react'
import { ShortlistItem } from '@/hooks/useDashboard'
import { getScoreColor, formatScore } from '@/lib/utils'
import api from '@/lib/api'
import { useQueryClient } from '@tanstack/react-query'

interface ShortlistTableProps {
  items: ShortlistItem[]
  loading?: boolean
}

function ScoreRing({ score }: { score: number }) {
  const color = getScoreColor(score)
  const radius = 18
  const circ = 2 * Math.PI * radius
  const pct = Math.min(100, Math.max(0, score)) / 100
  const dashOffset = circ * (1 - pct)

  return (
    <div className="relative w-12 h-12 flex items-center justify-center">
      <svg width="48" height="48" className="-rotate-90">
        <circle cx="24" cy="24" r={radius} stroke="#2A2550" strokeWidth="3" fill="none" />
        <circle
          cx="24" cy="24" r={radius}
          stroke={color} strokeWidth="3" fill="none"
          strokeDasharray={circ}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
        />
      </svg>
      <span className="absolute text-xs font-bold" style={{ color }}>
        {formatScore(score)}
      </span>
    </div>
  )
}

const STATUS_COLORS: Record<string, string> = {
  shortlisted: 'text-green-400 bg-green-400/10',
  approved: 'text-purple-400 bg-purple-400/10',
  pending: 'text-yellow-400 bg-yellow-400/10',
  rejected: 'text-red-400 bg-red-400/10',
}

export default function ShortlistTable({ items, loading }: ShortlistTableProps) {
  const router = useRouter()
  const queryClient = useQueryClient()

  const handleApprove = async (evaluationId: string) => {
    await api.patch(`/evaluations/${evaluationId}/approve`)
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }

  const handleReject = async (evaluationId: string) => {
    await api.patch(`/evaluations/${evaluationId}/reject`)
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }

  if (loading) {
    return (
      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-text-primary font-semibold mb-4">Top Shortlist</h3>
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-16 bg-elevated rounded-lg animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="bg-card border border-border rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-text-primary font-semibold">Top Shortlist</h3>
        <span className="text-text-muted text-xs">{items.length} candidates</span>
      </div>
      <div className="space-y-2">
        {items.map((item, idx) => (
          <div
            key={item.evaluation_id}
            className="flex items-center gap-4 p-3 rounded-lg hover:bg-elevated transition-colors group"
          >
            <span className="text-text-muted text-xs w-4 flex-shrink-0">#{idx + 1}</span>
            <ScoreRing score={item.overall_score} />
            <div className="flex-1 min-w-0">
              <p className="text-text-primary text-sm font-medium">{item.candidate_name}</p>
              <p className="text-text-muted text-xs">
                {item.candidate_role} · {item.candidate_company}
              </p>
            </div>
            <div className="flex items-center gap-1 flex-wrap max-w-[200px]">
              {(item.candidate_skills || []).slice(0, 3).map((skill) => (
                <span key={skill} className="text-[10px] bg-purple-600/20 text-purple-300 px-2 py-0.5 rounded">
                  {skill}
                </span>
              ))}
            </div>
            <span className={`text-xs px-2 py-0.5 rounded font-medium ${STATUS_COLORS[item.status] || STATUS_COLORS.pending}`}>
              {item.status}
            </span>
            <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
              <button
                onClick={() => router.push(`/candidates/${item.candidate_id}`)}
                className="p-1.5 text-text-muted hover:text-purple-400 transition-colors"
                title="View profile"
              >
                <Eye className="w-4 h-4" />
              </button>
              {item.status === 'shortlisted' && (
                <>
                  <button
                    onClick={() => handleApprove(item.evaluation_id)}
                    className="p-1.5 text-text-muted hover:text-green-400 transition-colors"
                    title="Approve"
                  >
                    <CheckCircle className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => handleReject(item.evaluation_id)}
                    className="p-1.5 text-text-muted hover:text-red-400 transition-colors"
                    title="Reject"
                  >
                    <XCircle className="w-4 h-4" />
                  </button>
                </>
              )}
            </div>
          </div>
        ))}
        {items.length === 0 && (
          <div className="text-center py-8 text-text-muted text-sm">
            No shortlisted candidates yet. Create a job role to start ARIA.
          </div>
        )}
      </div>
    </div>
  )
}
