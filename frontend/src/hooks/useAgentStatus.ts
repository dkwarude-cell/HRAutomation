'use client'
import { useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import api from '@/lib/api'
import { useAppStore, AgentStatus } from '@/store/useAppStore'
import { getToken, isAuthenticated } from '@/lib/auth'

export function useAgentStatus() {
  const setAgentStatuses = useAppStore((s) => s.setAgentStatuses)
  const wsRef = useRef<WebSocket | null>(null)
  const authenticated = typeof window !== 'undefined' ? isAuthenticated() : false

  const query = useQuery<AgentStatus[]>({
    queryKey: ['agents', 'status'],
    queryFn: async () => {
      const res = await api.get('/agents/status')
      return res.data
    },
    refetchInterval: 10000,
    enabled: authenticated,
  })

  useEffect(() => {
    if (query.data) {
      setAgentStatuses(query.data)
    }
  }, [query.data, setAgentStatuses])

  useEffect(() => {
    if (!authenticated) return

    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'
    const wsUrl = apiUrl.replace('http', 'ws').replace('/api/v1', '') + '/api/v1/agents/ws/agent-events?token=' + encodeURIComponent(getToken() || '')

    let stopped = false

    const connect = () => {
      if (stopped) return
      try {
        const ws = new WebSocket(wsUrl)
        wsRef.current = ws

        ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            if (data.type === 'agent_log') {
              query.refetch()
            }
          } catch {
            // ignore parse errors
          }
        }

        ws.onerror = () => {
          // silently fail, polling will cover it
        }

        ws.onclose = () => {
          if (!stopped) setTimeout(connect, 5000)
        }
      } catch {
        // WebSocket not available
      }
    }

    connect()

    return () => {
      stopped = true
      if (wsRef.current) {
        wsRef.current.onclose = null
        wsRef.current.close()
      }
    }
  }, [authenticated])

  return query
}
