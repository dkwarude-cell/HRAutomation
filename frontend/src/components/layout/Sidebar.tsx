'use client'
import Link from 'next/link'
import { usePathname, useRouter } from 'next/navigation'
import { BarChart3, Cpu, LayoutDashboard, LogOut, Mail, Search, Settings, TrendingUp, UsersRound } from 'lucide-react'
import { cn } from '@/lib/utils'
import { getCurrentUser, removeToken } from '@/lib/auth'
import { Avatar } from '@/components/ui/kit'

const NAV = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/discovery', label: 'Talent Discovery', icon: Search },
  { href: '/outreach', label: 'Outreach', icon: Mail },
  { href: '/predictions', label: 'Predictions', icon: TrendingUp },
  { href: '/analytics', label: 'Analytics', icon: BarChart3 },
  { href: '/agents', label: 'Agents', icon: Cpu },
  { href: '/team', label: 'Team', icon: UsersRound },
  { href: '/settings', label: 'Settings', icon: Settings },
]

export function AriaMark({ size = 34 }: { size?: number }) {
  return (
    <div className="flex flex-shrink-0 items-center justify-center rounded-lg border border-brand/40 bg-brand/15"
      style={{ width: size, height: size }}>
      <svg width={size * 0.6} height={size * 0.6} viewBox="0 0 20 20" fill="none" aria-hidden>
        <path d="M10 2L3 16h3.5l1.2-2.8h4.6L13.5 16H17L10 2z" fill="rgb(var(--brand-soft))" opacity="0.9" />
        <circle cx="10" cy="2" r="1.5" fill="rgb(var(--brand))" />
        <circle cx="3" cy="16" r="1.5" fill="rgb(var(--brand))" />
        <circle cx="17" cy="16" r="1.5" fill="rgb(var(--brand))" />
      </svg>
    </div>
  )
}

export default function Sidebar() {
  const pathname = usePathname()
  const router = useRouter()
  const user = getCurrentUser()

  const signOut = () => {
    removeToken()
    router.push('/login')
  }

  return (
    <aside className="flex h-screen w-[240px] flex-shrink-0 flex-col border-r border-border bg-sidebar">
      <div className="px-5 pb-5 pt-6">
        <div className="flex items-center gap-2.5">
          <AriaMark />
          <div>
            <p className="font-display text-base font-bold leading-none tracking-wide text-text-primary">ARIA</p>
            <p className="mt-1 text-[10px] uppercase tracking-[0.14em] text-text-muted">by DW SYSTEMS</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(href + '/') ||
            (href === '/discovery' && pathname.startsWith('/candidates'))
          return (
            <Link key={href} href={href}
              className={cn('flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13.5px] transition-colors',
                active ? 'bg-brand/15 font-semibold text-brand-soft'
                  : 'text-text-secondary hover:bg-brand/5 hover:text-text-primary')}>
              <Icon className="h-4 w-4" />
              <span>{label}</span>
              {active && <span className="ml-auto h-1 w-1 rounded-full bg-brand-soft" />}
            </Link>
          )
        })}
      </nav>

      <div className="space-y-1 p-3">
        <div className="flex items-center gap-3 rounded-xl border border-border bg-card p-3">
          <Avatar name={user?.full_name} size={32} />
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-semibold text-text-primary">{user?.full_name || 'Recruiter'}</p>
            <p className="truncate text-[11px] text-text-muted">{user?.company || user?.email || ''}</p>
          </div>
        </div>
        <button onClick={signOut}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-[13px] text-text-muted transition-colors hover:bg-critical/10 hover:text-critical">
          <LogOut className="h-4 w-4" /> Sign out
        </button>
      </div>
    </aside>
  )
}
