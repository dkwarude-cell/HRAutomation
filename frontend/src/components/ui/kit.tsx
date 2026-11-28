'use client'
/**
 * ARIA UI kit: the building blocks every page uses. Colours come only from theme
 * tokens (see globals.css / tailwind.config.js), so light and dark both work.
 */
import { forwardRef, useEffect, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode,
  type SelectHTMLAttributes, type TextareaHTMLAttributes } from 'react'
import { Loader2, X } from 'lucide-react'
import { cn } from '@/lib/utils'

// ---------------------------------------------------------------- Button

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success'
type Size = 'sm' | 'md'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-brand text-white hover:bg-brand-strong shadow-sm',
  secondary: 'border border-brand/60 text-brand-soft hover:bg-brand/10',
  ghost: 'border border-border text-text-secondary hover:text-text-primary hover:bg-elevated',
  danger: 'border border-critical/40 text-critical hover:bg-critical/10',
  success: 'bg-success text-white hover:opacity-90 shadow-sm',
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  size?: Size
  loading?: boolean
  icon?: ReactNode
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = 'primary', size = 'md', loading, icon, className, children, disabled, ...rest }, ref,
) {
  return (
    <button
      ref={ref}
      disabled={disabled || loading}
      className={cn(
        'inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-lg font-semibold transition-colors',
        'disabled:cursor-not-allowed disabled:opacity-50',
        size === 'sm' ? 'px-3 py-1.5 text-xs' : 'px-4 py-2 text-[13px]',
        VARIANTS[variant], className,
      )}
      {...rest}
    >
      {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : icon}
      {children}
    </button>
  )
})

// ---------------------------------------------------------------- Surfaces

export function Card({ className, children, ...rest }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('card', className)} {...rest}>{children}</div>
}

export function CardHeader({ title, subtitle, action, icon }: {
  title: ReactNode; subtitle?: ReactNode; action?: ReactNode; icon?: ReactNode
}) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-border px-5 py-4">
      <div className="flex min-w-0 items-center gap-2">
        {icon}
        <h2 className="truncate text-[15px] font-semibold text-text-primary">
          {title}
          {subtitle && <span className="font-normal text-text-secondary"> — {subtitle}</span>}
        </h2>
      </div>
      {action}
    </div>
  )
}

export function PageHeader({ title, badge, actions, back }: {
  title: ReactNode; badge?: ReactNode; actions?: ReactNode; back?: ReactNode
}) {
  return (
    <div className="mb-6 flex flex-wrap items-center gap-3">
      {back}
      <h1 className="text-xl font-semibold text-text-primary">{title}</h1>
      {badge}
      <div className="flex-1" />
      <div className="flex flex-wrap items-center gap-2">{actions}</div>
    </div>
  )
}

// ---------------------------------------------------------------- Status & data

type Tone = 'brand' | 'info' | 'success' | 'warning' | 'danger' | 'critical' | 'neutral'

const TONES: Record<Tone, string> = {
  brand: 'bg-brand/10 text-brand-soft border-brand/25',
  info: 'bg-info/10 text-info border-info/25',
  success: 'bg-success/10 text-success border-success/25',
  warning: 'bg-warning/10 text-warning border-warning/30',
  danger: 'bg-danger/10 text-danger border-danger/25',
  critical: 'bg-critical/10 text-critical border-critical/25',
  neutral: 'bg-elevated text-text-secondary border-border',
}

export function Badge({ tone = 'neutral', children, className, dot }: {
  tone?: Tone; children: ReactNode; className?: string; dot?: boolean
}) {
  return (
    <span className={cn('inline-flex w-fit items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11px] font-semibold',
      TONES[tone], className)}>
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" />}
      {children}
    </span>
  )
}

export function SkillPill({ children, highlight }: { children: ReactNode; highlight?: boolean }) {
  return (
    <span className={cn('whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-medium',
      highlight ? 'border-success/30 bg-success/10 text-success' : 'border-brand/20 bg-brand/10 text-brand-soft')}>
      {children}
    </span>
  )
}

export function PulseDot({ className = 'bg-brand' }: { className?: string }) {
  return (
    <span className="relative flex h-2 w-2 flex-shrink-0">
      <span className={cn('absolute inline-flex h-full w-full animate-ping rounded-full opacity-60', className)} />
      <span className={cn('relative inline-flex h-2 w-2 rounded-full', className)} />
    </span>
  )
}

export function scoreTone(score: number): Tone {
  return score >= 85 ? 'brand' : score >= 70 ? 'info' : score >= 55 ? 'warning' : 'danger'
}

const RING_COLOUR: Record<Tone, string> = {
  brand: 'rgb(var(--brand))', info: 'rgb(var(--info))', warning: 'rgb(var(--warning))',
  danger: 'rgb(var(--danger))', success: 'rgb(var(--success))', critical: 'rgb(var(--critical))',
  neutral: 'rgb(var(--text-3))',
}

export function ScoreRing({ score, size = 40, label }: { score: number; size?: number; label?: string }) {
  const stroke = size >= 64 ? 6 : 4
  const r = (size - stroke - 2) / 2
  const circ = 2 * Math.PI * r
  const pct = Math.max(0, Math.min(100, score))
  return (
    <div className="relative flex flex-shrink-0 items-center justify-center" style={{ width: size, height: size }}
      title={`${Math.round(pct)}% match`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgb(var(--elevated))" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={RING_COLOUR[scoreTone(pct)]} strokeWidth={stroke}
          strokeDasharray={`${(pct / 100) * circ} ${circ}`} strokeLinecap="round" />
      </svg>
      <div className="absolute flex flex-col items-center leading-none">
        <span className={cn('num font-bold text-text-primary', size >= 64 ? 'text-xl' : 'text-[11px]')}>
          {Math.round(pct)}{size >= 64 ? '%' : ''}
        </span>
        {label && <span className="mt-1 text-[9px] text-text-muted">{label}</span>}
      </div>
    </div>
  )
}

export function DimBar({ label, value, hint }: { label: string; value: number | null | undefined; hint?: string }) {
  const known = value !== null && value !== undefined
  return (
    <div title={hint}>
      <div className="mb-1 flex items-center justify-between">
        <span className="text-[11.5px] text-text-secondary">{label}</span>
        <span className="text-[11.5px] font-semibold text-brand-soft">{known ? `${Math.round(value!)}%` : '—'}</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-elevated">
        {known && <div className="h-full rounded-full bg-brand" style={{ width: `${Math.max(0, Math.min(100, value!))}%` }} />}
      </div>
    </div>
  )
}

export function Avatar({ name, size = 32, className }: { name?: string | null; size?: number; className?: string }) {
  const initials = (name || '?').split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]?.toUpperCase()).join('')
  return (
    <div className={cn('flex flex-shrink-0 items-center justify-center rounded-full border border-brand/30 bg-brand/15 font-semibold text-brand-soft', className)}
      style={{ width: size, height: size, fontSize: Math.max(10, size * 0.34) }}>
      {initials || '?'}
    </div>
  )
}

export function Stat({ label, value, sub, icon, tone = 'brand' }: {
  label: string; value: ReactNode; sub?: ReactNode; icon?: ReactNode; tone?: Tone
}) {
  return (
    <Card className="p-5">
      <div className="mb-3 flex items-start justify-between">
        <span className="text-xs font-medium text-text-secondary">{label}</span>
        {icon && <div className={cn('flex h-8 w-8 items-center justify-center rounded-lg border', TONES[tone])}>{icon}</div>}
      </div>
      <div className="num mb-2 text-[32px] font-extrabold leading-none text-text-primary">{value}</div>
      {sub && <div className="text-xs font-medium text-text-secondary">{sub}</div>}
    </Card>
  )
}

export function Spark({ data, className = 'text-brand' }: { data: number[]; className?: string }) {
  if (data.length < 2) return null
  const w = 72, h = 28
  const max = Math.max(...data), min = Math.min(...data)
  const pts = data.map((v, i) => [(i / (data.length - 1)) * w, h - ((v - min) / (max - min || 1)) * (h - 6) - 3])
  const last = pts[pts.length - 1]
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className={className} aria-hidden>
      <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke="currentColor" strokeWidth="2"
        strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={last[0]} cy={last[1]} r="3" fill="currentColor" />
    </svg>
  )
}

export function Empty({ icon, title, body, action }: {
  icon?: ReactNode; title: string; body?: ReactNode; action?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      {icon && <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand/10 text-brand-soft">{icon}</div>}
      <p className="text-sm font-semibold text-text-primary">{title}</p>
      {body && <p className="mt-1.5 max-w-sm text-[13px] leading-relaxed text-text-secondary">{body}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function Callout({ tone = 'brand', icon, title, children }: {
  tone?: Tone; icon?: ReactNode; title?: ReactNode; children: ReactNode
}) {
  const edge: Record<Tone, string> = {
    brand: 'border-l-brand', info: 'border-l-info', success: 'border-l-success', warning: 'border-l-warning',
    danger: 'border-l-danger', critical: 'border-l-critical', neutral: 'border-l-border-strong',
  }
  return (
    <div className={cn('rounded-xl border border-border border-l-4 bg-card p-4', edge[tone])}>
      {title && <div className="mb-1.5 flex items-center gap-2 text-[13px] font-semibold text-text-primary">{icon}{title}</div>}
      <div className="text-[13px] leading-relaxed text-text-secondary">{children}</div>
    </div>
  )
}

// ---------------------------------------------------------------- Forms

export function Field({ label, hint, error, children }: {
  label: string; hint?: ReactNode; error?: string | null; children: ReactNode
}) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-semibold text-text-secondary">{label}</span>
      {children}
      {error ? <span className="mt-1 block text-xs text-critical">{error}</span>
        : hint ? <span className="mt-1 block text-xs text-text-muted">{hint}</span> : null}
    </label>
  )
}

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(function Input(
  { className, ...rest }, ref) {
  return <input ref={ref} className={cn('input', className)} {...rest} />
})

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function Textarea(
  { className, ...rest }, ref) {
  return <textarea ref={ref} className={cn('input min-h-[96px] resize-y leading-relaxed', className)} {...rest} />
})

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={cn('input cursor-pointer pr-8', className)} {...rest}>{children}</select>
}

export function Segmented<T extends string>({ value, options, onChange }: {
  value: T; options: { value: T; label: string }[]; onChange: (v: T) => void
}) {
  return (
    <div className="inline-flex rounded-lg border border-border bg-elevated p-0.5">
      {options.map((o) => (
        <button key={o.value} type="button" onClick={() => onChange(o.value)}
          className={cn('rounded-md px-3 py-1.5 text-xs font-semibold transition-colors',
            value === o.value ? 'bg-card text-text-primary shadow-sm' : 'text-text-muted hover:text-text-primary')}>
          {o.label}
        </button>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------- Modal

export function Modal({ open, onClose, title, subtitle, children, footer, width = 560 }: {
  open: boolean; onClose: () => void; title: ReactNode; subtitle?: ReactNode; children: ReactNode
  footer?: ReactNode; width?: number
}) {
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm" onMouseDown={onClose}>
      <div role="dialog" aria-modal className="animate-fade-in flex max-h-[90vh] w-full flex-col rounded-2xl border border-border bg-card shadow-elevated"
        style={{ maxWidth: width }} onMouseDown={(e) => e.stopPropagation()}>
        <div className="flex items-start justify-between gap-4 border-b border-border px-6 py-4">
          <div>
            <h2 className="text-base font-semibold text-text-primary">{title}</h2>
            {subtitle && <p className="mt-0.5 text-xs text-text-secondary">{subtitle}</p>}
          </div>
          <button onClick={onClose} aria-label="Close" className="rounded-lg p-1 text-text-muted hover:bg-elevated hover:text-text-primary">
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="overflow-y-auto px-6 py-5">{children}</div>
        {footer && <div className="flex justify-end gap-2 border-t border-border px-6 py-4">{footer}</div>}
      </div>
    </div>
  )
}

// ---------------------------------------------------------------- Tabs

export function Tabs<T extends string>({ value, tabs, onChange }: {
  value: T; tabs: { value: T; label: string; count?: number }[]; onChange: (v: T) => void
}) {
  return (
    <div className="flex gap-1 border-b border-border">
      {tabs.map((t) => (
        <button key={t.value} onClick={() => onChange(t.value)}
          className={cn('-mb-px flex items-center gap-2 border-b-2 px-3 py-2.5 text-[13px] font-semibold transition-colors',
            value === t.value ? 'border-brand text-text-primary' : 'border-transparent text-text-muted hover:text-text-primary')}>
          {t.label}
          {t.count !== undefined && <span className="rounded-full bg-elevated px-1.5 text-[10px] text-text-secondary">{t.count}</span>}
        </button>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------- helpers

export function apiError(err: unknown, fallback = 'Something went wrong'): string {
  const detail = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg)
  return fallback
}
