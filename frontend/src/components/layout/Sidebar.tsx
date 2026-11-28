'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import {
  LayoutDashboard,
  Search,
  Users,
  Mail,
  TrendingUp,
  Bot,
  BarChart3,
  Zap,
  LogOut,
  Crown,
  Settings,
  CreditCard,
  UsersRound,
} from 'lucide-react'
import { cn } from '@/lib/utils'
import { getCurrentUser, removeToken } from '@/lib/auth'
import { useRouter } from 'next/navigation'

const navItems = [
  { href: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/discovery', label: 'Discovery', icon: Search },
  { href: '/outreach', label: 'Outreach', icon: Mail },
  { href: '/predictions', label: 'Predictions', icon: TrendingUp },
  { href: '/agents', label: 'Agents', icon: Bot },
  { href: '/analytics', label: 'Analytics', icon: BarChart3 },
  { href: '/team', label: 'Team', icon: UsersRound },
  { href: '/settings', label: 'Settings', icon: Settings },
  { href: '/billing', label: 'Billing', icon: CreditCard },
]

export default function Sidebar() {
  const pathname = usePathname()
  const router = useRouter()
  const user = getCurrentUser()

  const handleLogout = () => {
    removeToken()
    router.push('/login')
  }

  return (
    <aside className="w-[220px] flex-shrink-0 flex flex-col h-screen bg-sidebar border-r border-border">
      <div className="px-5 py-6 border-b border-border">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-purple-600 flex items-center justify-center shadow-purple">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <div>
            <p className="text-text-primary font-bold text-lg leading-none tracking-tight">ARIA</p>
            <p className="text-text-muted text-[10px] mt-0.5 tracking-widest uppercase">by DW SYSTEMS</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {navItems.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(href + '/')
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all',
                active
                  ? 'bg-purple-600/20 text-purple-300 border border-purple-600/30'
                  : 'text-text-secondary hover:text-text-primary hover:bg-elevated'
              )}
            >
              <Icon className={cn('w-4 h-4', active ? 'text-purple-400' : 'text-text-muted')} />
              {label}
            </Link>
          )
        })}
      </nav>

      <div className="px-3 py-4 border-t border-border">
        <div className="flex items-center gap-3 px-3 py-2.5 rounded-lg bg-elevated mb-2">
          <div className="w-8 h-8 rounded-full bg-purple-600/40 flex items-center justify-center flex-shrink-0">
            <span className="text-purple-300 text-xs font-bold">
              {user?.full_name?.charAt(0) || 'U'}
            </span>
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-text-primary text-xs font-semibold truncate">{user?.full_name || 'User'}</p>
            <p className="text-text-muted text-[10px] truncate">{user?.email || ''}</p>
          </div>
          <div className="flex-shrink-0">
            <span className="flex items-center gap-1 bg-purple-600/30 text-purple-300 text-[9px] font-bold px-1.5 py-0.5 rounded uppercase tracking-wider">
              <Crown className="w-2.5 h-2.5" />
              Pro
            </span>
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-text-muted hover:text-red-400 hover:bg-red-400/10 text-sm transition-all"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </aside>
  )
}
