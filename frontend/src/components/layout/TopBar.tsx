'use client'
import { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Briefcase, Check, ChevronDown, Moon, Plus, Sun } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useTheme } from '@/lib/theme'
import { useAppStore, type JobRole } from '@/store/useAppStore'
import GlobalSearch from '@/components/ui/GlobalSearch'
import { NotificationCenter } from '@/components/ui/NotificationCenter'
import CreateJobModal from '@/components/jobs/CreateJobModal'

export default function TopBar() {
  const { currentJobRole, setCurrentJobRole } = useAppStore()
  const { isDark, toggle } = useTheme()
  const [menu, setMenu] = useState(false)
  const [creating, setCreating] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)

  const { data: jobs } = useQuery<JobRole[]>({
    queryKey: ['jobs'],
    queryFn: async () => (await api.get('/jobs')).data,
  })

  // Keep the selected role valid: pick the newest when none (or a deleted one) is selected.
  useEffect(() => {
    if (!jobs) return
    if (jobs.length === 0) { if (currentJobRole) setCurrentJobRole(null); return }
    if (!currentJobRole || !jobs.some((j) => j.id === currentJobRole.id)) setCurrentJobRole(jobs[0])
  }, [jobs, currentJobRole, setCurrentJobRole])

  useEffect(() => {
    const close = (e: MouseEvent) => { if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenu(false) }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [])

  return (
    <header className="sticky top-0 z-30 flex h-14 flex-shrink-0 items-center gap-3 border-b border-border bg-background/85 px-6 backdrop-blur">
      <div className="min-w-0 max-w-md flex-1">
        <GlobalSearch />
      </div>
      <div className="flex-1" />

      <div className="relative" ref={menuRef}>
        <button onClick={() => setMenu((m) => !m)}
          className="flex items-center gap-2 rounded-lg border border-brand/50 px-3 py-1.5 text-[13px] font-medium text-brand-soft transition-colors hover:bg-brand/10">
          <Briefcase className="h-3.5 w-3.5" />
          <span className="max-w-[200px] truncate">
            {currentJobRole ? <>Hiring for: <span className="text-text-primary">{currentJobRole.title}</span></> : 'No roles yet'}
          </span>
          <ChevronDown className="h-3.5 w-3.5" />
        </button>
        {menu && (
          <div className="animate-fade-in absolute right-0 top-full z-50 mt-2 w-72 overflow-hidden rounded-xl border border-border bg-card shadow-elevated">
            <div className="max-h-72 overflow-y-auto py-1">
              {jobs?.map((job) => (
                <button key={job.id} onClick={() => { setCurrentJobRole(job); setMenu(false) }}
                  className="flex w-full items-center gap-2 px-4 py-2.5 text-left text-[13px] text-text-secondary hover:bg-elevated hover:text-text-primary">
                  <span className="flex-1 truncate">{job.title}</span>
                  {currentJobRole?.id === job.id && <Check className="h-3.5 w-3.5 text-brand-soft" />}
                </button>
              ))}
              {(!jobs || jobs.length === 0) && <p className="px-4 py-3 text-[13px] text-text-muted">Create your first role to start.</p>}
            </div>
            <button onClick={() => { setMenu(false); setCreating(true) }}
              className="flex w-full items-center gap-2 border-t border-border px-4 py-2.5 text-[13px] font-semibold text-brand-soft hover:bg-brand/10">
              <Plus className="h-3.5 w-3.5" /> New role
            </button>
          </div>
        )}
      </div>

      <button onClick={() => setCreating(true)}
        className="flex items-center gap-1.5 rounded-lg bg-brand px-3.5 py-1.5 text-[13px] font-semibold text-white shadow-sm transition-colors hover:bg-brand-strong">
        <Plus className="h-3.5 w-3.5" /> New Role
      </button>

      <button onClick={toggle} aria-label={isDark ? 'Switch to light theme' : 'Switch to dark theme'}
        title={isDark ? 'Light theme' : 'Dark theme'}
        className={cn('flex h-9 w-9 items-center justify-center rounded-lg border border-border text-text-secondary transition-colors',
          'hover:bg-elevated hover:text-text-primary')}>
        {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      </button>

      <NotificationCenter />

      <CreateJobModal open={creating} onClose={() => setCreating(false)} />
    </header>
  )
}
