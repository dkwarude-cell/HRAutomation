'use client'
import './globals.css'
import { useState, useEffect } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Sidebar from '@/components/layout/Sidebar'
import TopBar from '@/components/layout/TopBar'
import { isAuthenticated } from '@/lib/auth'
import { useAgentStatus } from '@/hooks/useAgentStatus'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 10000,
    },
  },
})

const PUBLIC_ROUTES = ['/login', '/candidate', '/onboarding', '/reset-password', '/forgot-password']

function isPublicRoute(pathname: string) {
  return PUBLIC_ROUTES.some((p) => pathname === p || pathname.startsWith(p + '/'))
}

function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const router = useRouter()
  const [mounted, setMounted] = useState(false)
  const isPublic = isPublicRoute(pathname)

  // Only run agent status polling when authenticated (not on public routes)
  useAgentStatus()

  useEffect(() => {
    setMounted(true)
    if (!isPublic && !isAuthenticated()) {
      router.replace('/login')
    }
  }, [pathname, isPublic, router])

  if (!mounted) return null
  if (isPublic) return <>{children}</>

  // Extra guard: if not authenticated, render nothing (redirect is in flight)
  if (!isAuthenticated()) return null

  return (
    <div className="flex h-screen bg-background overflow-hidden">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto p-6">
          {children}
        </main>
      </div>
    </div>
  )
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <head>
        <title>ARIA — Recruitment Intelligence</title>
        <meta name="description" content="Multi-agent AI recruitment platform" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <QueryClientProvider client={queryClient}>
          <AppShell>{children}</AppShell>
        </QueryClientProvider>
      </body>
    </html>
  )
}
