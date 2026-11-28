'use client'
import { useQuery } from '@tanstack/react-query'
import api from '@/lib/api'

export interface Metrics {
  total_candidates: number
  high_score_matches: number
  outreach_sent: number
  outreach_opened: number
  outreach_replied: number
  avg_time_to_shortlist_hours: number | null
  total_evaluations: number
  shortlisted_count: number
}

export interface ActivityItem {
  id: string
  agent: string
  action: string
  message?: string
  status: string
  time_ago: string
  created_at: string
}

export interface ShortlistItem {
  evaluation_id: string
  candidate_id: string
  candidate_name: string
  candidate_role?: string
  candidate_company?: string
  candidate_skills: string[]
  overall_score: number
  technical_score: number
  experience_score: number
  similarity_score: number
  status: string
  rank: number
}

export function useMetrics(refetchInterval?: number) {
  return useQuery<Metrics>({
    queryKey: ['dashboard', 'metrics'],
    queryFn: async () => {
      const res = await api.get('/dashboard/metrics')
      return res.data
    },
    refetchInterval: refetchInterval || 30000,
  })
}

export function useActivity(limit: number = 20, refetchInterval?: number) {
  return useQuery<ActivityItem[]>({
    queryKey: ['dashboard', 'activity', limit],
    queryFn: async () => {
      const res = await api.get('/dashboard/activity', { params: { limit } })
      return res.data
    },
    refetchInterval: refetchInterval || 30000,
  })
}

export function useShortlist(jobRoleId?: string, limit: number = 5) {
  return useQuery<ShortlistItem[]>({
    queryKey: ['dashboard', 'shortlist', jobRoleId, limit],
    queryFn: async () => {
      const params: Record<string, string | number> = { limit }
      if (jobRoleId) params.job_role_id = jobRoleId
      const res = await api.get('/dashboard/shortlist', { params })
      return res.data
    },
    refetchInterval: 30000,
  })
}
