'use client'
import { useEffect, useState } from 'react'
import api from '@/lib/api'
import { Search, Brain, Mail, MailOpen, MessageSquare, Check, X, Clock } from 'lucide-react'

interface JourneyEvent {
  id: string
  event_type: string
  event_data: Record<string, any>
  created_at: string
}

const EVENT_META: Record<string, { color: string; bg: string; label: string; Icon: any }> = {
  sourced: { color: 'text-blue-300', bg: 'bg-blue-500/20 border-blue-500/40', label: 'Sourced by Scout', Icon: Search },
  scored: { color: 'text-purple-300', bg: 'bg-purple-500/20 border-purple-500/40', label: 'Scored by Evaluator', Icon: Brain },
  shortlisted: { color: 'text-green-300', bg: 'bg-green-500/20 border-green-500/40', label: 'Shortlisted', Icon: Check },
  outreach_drafted: { color: 'text-yellow-300', bg: 'bg-yellow-500/20 border-yellow-500/40', label: 'Outreach drafted', Icon: Mail },
  outreach_sent: { color: 'text-cyan-300', bg: 'bg-cyan-500/20 border-cyan-500/40', label: 'Outreach sent', Icon: Mail },
  outreach_opened: { color: 'text-cyan-300', bg: 'bg-cyan-500/20 border-cyan-500/40', label: 'Opened email', Icon: MailOpen },
  replied: { color: 'text-emerald-300', bg: 'bg-emerald-500/20 border-emerald-500/40', label: 'Replied', Icon: MessageSquare },
  rejected: { color: 'text-red-300', bg: 'bg-red-500/20 border-red-500/40', label: 'Rejected', Icon: X },
  hired: { color: 'text-emerald-300', bg: 'bg-emerald-500/20 border-emerald-500/40', label: 'Hired', Icon: Check },
}

interface Props {
  candidateId: string
  jobRoleId: string
}

export default function JourneyTimeline({ candidateId, jobRoleId }: Props) {
  const [events, setEvents] = useState<JourneyEvent[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    api.get(`/candidates/${candidateId}/journey`, { params: { job_role_id: jobRoleId } })
      .then((r) => setEvents(r.data || []))
      .catch(() => setEvents([]))
      .finally(() => setLoading(false))
  }, [candidateId, jobRoleId])

  if (loading) {
    return <div className="text-text-muted text-sm p-4">Loading journey...</div>
  }

  if (events.length === 0) {
    return (
      <div className="text-center py-8">
        <Clock className="w-8 h-8 text-text-muted mx-auto mb-2" />
        <p className="text-text-muted text-sm">No journey events yet</p>
      </div>
    )
  }

  return (
    <div className="relative pl-6">
      <div className="absolute left-2 top-2 bottom-2 w-px bg-border" />
      <div className="space-y-4">
        {events.map((event) => {
          const meta = EVENT_META[event.event_type] || {
            color: 'text-text-secondary',
            bg: 'bg-elevated border-border',
            label: event.event_type,
            Icon: Clock,
          }
          const Icon = meta.Icon
          return (
            <div key={event.id} className="relative">
              <div className={`absolute -left-[18px] top-1 w-4 h-4 rounded-full border-2 ${meta.bg}`} />
              <div className="bg-elevated border border-border rounded-lg p-3">
                <div className="flex items-center gap-2 mb-1">
                  <Icon className={`w-4 h-4 ${meta.color}`} />
                  <p className={`text-sm font-semibold ${meta.color}`}>{meta.label}</p>
                  <span className="text-text-muted text-xs ml-auto">
                    {new Date(event.created_at).toLocaleString()}
                  </span>
                </div>
                {Object.keys(event.event_data || {}).length > 0 && (
                  <pre className="text-text-muted text-[10px] mt-1 overflow-x-auto">
                    {JSON.stringify(event.event_data, null, 2)}
                  </pre>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
