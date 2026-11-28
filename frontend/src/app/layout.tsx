'use client'
import './globals.css'
import { useEffect, useState } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Sidebar from '@/components/layout/Sidebar'
import TopBar from '@/components/layout/TopBar'
import ToastContainer from '@/components/ui/Toast'
import { isAuthenticated } from '@/lib/auth'
import { THEME_BOOT_SCRIPT } from '@/lib/theme'
import { useAgentStatus } from '@/hooks/useAgentStatus'

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 10000, refetchOnWindowFocus: false } },
})

const PUBLIC_ROUTES = ['/login', '/candidate', '/reset-password', '/forgot-password']

function isPublicRoute(pathname: string) {
  return PUBLIC_ROUTES.some((p) => pathname === p || pathname.startsWith(p + '/'))
}

function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()
  const router = useRouter()
  const [mounted, setMounted] = useState(false)
  const isPublic = isPublicRoute(pathname)

  useAgentStatus()

  useEffect(() => {
    setMounted(true)
    if (!isPublic && !isAuthenticated()) router.replace('/login')
  }, [pathname, isPublic, router])

  if (!mounted) return null
  if (isPublic) return <>{children}</>
  if (!isAuthenticated()) return null

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <TopBar />
        <main className="flex-1 overflow-y-auto px-8 py-6">
          <div className="mx-auto max-w-[1400px] animate-fade-in">{children}</div>
        </main>
      </div>
    </div>
  )
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <title>ARIA — Recruitment Intelligence by DW SYSTEMS</title>
        <meta charSet="utf-8" />
        <meta name="description" content="ARIA: multi-agent AI recruitment platform by DW SYSTEMS" />
        <script dangerouslySetInnerHTML={{ __html: THEME_BOOT_SCRIPT }} />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Poppins:wght@600;700;800&family=JetBrains+Mono:wght@400;500&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <QueryClientProvider client={queryClient}>
          <AppShell>{children}</AppShell>
          <ToastContainer />
        </QueryClientProvider>
      </body>
    </html>
  )
}
