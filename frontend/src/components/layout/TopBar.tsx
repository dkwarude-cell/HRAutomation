'use client'
import { usePathname, useRouter } from 'next/navigation'
import { Bell, ChevronDown, LogOut, User } from 'lucide-react'
import { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import api from '@/lib/api'
import { getCurrentUser, removeToken } from '@/lib/auth'
import { useAppStore } from '@/store/useAppStore'

const PAGE_TITLES: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/discovery': 'Talent Discovery',
  '/outreach': 'Outreach Campaigns',
  '/predictions': 'Hiring Predictions',
  '/agents': 'Agent Monitor',
  '/analytics': 'Analytics',
}

interface JobRole {
  id: string
  title: string
  status: string
}

export default function TopBar() {
  const pathname = usePathname()
  const router = useRouter()
  const [showUserMenu, setShowUserMenu] = useState(false)
  const [showJobMenu, setShowJobMenu] = useState(false)
  const { currentJobRole, setCurrentJobRole } = useAppStore()
  const user = getCurrentUser()

  const title = PAGE_TITLES[pathname] || 'ARIA'

  const { data: jobs } = useQuery<JobRole[]>({
    queryKey: ['jobs'],
    queryFn: async () => {
      const res = await api.get('/jobs')
      return res.data
    },
  })

  useEffect(() => {
    if (jobs && jobs.length > 0 && !currentJobRole) {
      setCurrentJobRole(jobs[0])
    }
  }, [jobs, currentJobRole, setCurrentJobRole])

  const handleLogout = () => {
    removeToken()
    router.push('/login')
  }

  return (
    <header className="h-14 flex items-center justify-between px-6 border-b border-border bg-background/80 backdrop-blur-sm sticky top-0 z-10">
      <h1 className="text-text-primary font-semibold text-lg">{title}</h1>

      <div className="flex items-center gap-3">
        <div className="relative">
          <button
            onClick={() => setShowJobMenu(!showJobMenu)}
            className="flex items-center gap-2 bg-elevated border border-border px-3 py-1.5 rounded-lg text-sm text-text-secondary hover:text-text-primary transition-colors"
          >
            <span className="w-2 h-2 rounded-full bg-green-400"></span>
            <span className="max-w-[160px] truncate">
              {currentJobRole?.title || 'Select Role'}
            </span>
            <ChevronDown className="w-3.5 h-3.5" />
          </button>
          {showJobMenu && (
            <div className="absolute right-0 top-full mt-1 w-56 bg-elevated border border-border rounded-xl shadow-elevated z-50">
              {jobs?.map((job) => (
                <button
                  key={job.id}
                  onClick={() => { setCurrentJobRole(job); setShowJobMenu(false) }}
                  className="w-full text-left px-4 py-2.5 text-sm text-text-secondary hover:text-text-primary hover:bg-card first:rounded-t-xl last:rounded-b-xl transition-colors"
                >
                  {job.title}
                </button>
              ))}
              {(!jobs || jobs.length === 0) && (
                <div className="px-4 py-3 text-sm text-text-muted">No roles yet</div>
              )}
            </div>
          )}
        </div>

        <button className="relative p-2 text-text-muted hover:text-text-primary transition-colors">
          <Bell className="w-5 h-5" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-purple-500 rounded-full border border-background"></span>
        </button>

        <div className="relative">
          <button
            onClick={() => setShowUserMenu(!showUserMenu)}
            className="flex items-center gap-2 hover:opacity-80 transition-opacity"
          >
            <div className="w-8 h-8 rounded-full bg-purple-600/40 flex items-center justify-center">
              <span className="text-purple-300 text-sm font-bold">
                {user?.full_name?.charAt(0) || 'U'}
              </span>
            </div>
          </button>
          {showUserMenu && (
            <div className="absolute right-0 top-full mt-1 w-48 bg-elevated border border-border rounded-xl shadow-elevated z-50">
              <div className="px-4 py-3 border-b border-border">
                <p className="text-text-primary text-sm font-semibold">{user?.full_name}</p>
                <p className="text-text-muted text-xs">{user?.email}</p>
              </div>
              <button
                onClick={handleLogout}
                className="w-full flex items-center gap-2 px-4 py-2.5 text-sm text-red-400 hover:bg-card rounded-b-xl transition-colors"
              >
                <LogOut className="w-4 h-4" />
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
