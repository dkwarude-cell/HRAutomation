import { create } from 'zustand'
import { UserData } from '@/lib/auth'

export interface JobRole {
  id: string
  title: string
  department?: string
  status: string
}

export interface AgentStatus {
  name: string
  status: string
  last_run?: string
  total_runs: number
  success_rate: number
}

interface AppState {
  currentJobRole: JobRole | null
  setCurrentJobRole: (jobRole: JobRole | null) => void

  user: UserData | null
  setUser: (user: UserData | null) => void

  agentStatuses: AgentStatus[]
  setAgentStatuses: (statuses: AgentStatus[]) => void

  sidebarOpen: boolean
  setSidebarOpen: (open: boolean) => void
}

export const useAppStore = create<AppState>((set) => ({
  currentJobRole: null,
  setCurrentJobRole: (jobRole) => set({ currentJobRole: jobRole }),

  user: null,
  setUser: (user) => set({ user }),

  agentStatuses: [],
  setAgentStatuses: (statuses) => set({ agentStatuses: statuses }),

  sidebarOpen: true,
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
}))
