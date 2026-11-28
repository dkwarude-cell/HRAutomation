'use client'
import { useCallback, useEffect, useState } from 'react'

export type ThemeChoice = 'light' | 'dark' | 'system'
const KEY = 'aria_theme'

/** Runs before React hydrates (see layout.tsx) so the page never flashes the wrong theme. */
export const THEME_BOOT_SCRIPT = `(function(){try{var c=localStorage.getItem('${KEY}')||'system';var d=c==='dark'||(c==='system'&&window.matchMedia('(prefers-color-scheme: dark)').matches);document.documentElement.classList.toggle('dark',d);}catch(e){}})();`

function systemPrefersDark() {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-color-scheme: dark)').matches
}

function apply(choice: ThemeChoice) {
  const dark = choice === 'dark' || (choice === 'system' && systemPrefersDark())
  document.documentElement.classList.toggle('dark', dark)
  return dark
}

export function useTheme() {
  const [choice, setChoice] = useState<ThemeChoice>('system')
  const [isDark, setIsDark] = useState(false)

  useEffect(() => {
    let saved: ThemeChoice = 'system'
    try { saved = (localStorage.getItem(KEY) as ThemeChoice) || 'system' } catch { /* private mode */ }
    setChoice(saved)
    setIsDark(apply(saved))
    const mq = window.matchMedia('(prefers-color-scheme: dark)')
    const onChange = () => setIsDark(apply((localStorage.getItem(KEY) as ThemeChoice) || 'system'))
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])

  const setTheme = useCallback((next: ThemeChoice) => {
    try { localStorage.setItem(KEY, next) } catch { /* private mode */ }
    setChoice(next)
    setIsDark(apply(next))
  }, [])

  return { choice, isDark, setTheme, toggle: () => setTheme(isDark ? 'light' : 'dark') }
}
