'use client'
import { Suspense, useEffect, useMemo, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Brain, ChevronLeft, ChevronRight, MapPin, Search, Sparkles, Upload, Users, X, Zap } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useAppStore } from '@/store/useAppStore'
import { useToast } from '@/hooks/useToast'
import { Avatar, Badge, Button, Card, Empty, Input, PageHeader, PulseDot, scoreTone, SkillPill, apiError } from '@/components/ui/kit'
import { Skeleton } from '@/components/ui/Skeleton'
import AddCandidatesModal from '@/components/candidates/AddCandidatesModal'

interface Candidate {
  id: string; full_name: string; current_role?: string | null; current_company?: string | null
  years_experience: number; skills: string[]; location?: string | null; source: string; created_at: string
}
interface Page { total: number; page: number; page_size: number; items: Candidate[] }
interface Evaluated { candidate_id: string; overall_score: number; status: string }

const PAGE_SIZE = 24
const SOURCE: Record<string, string> = { cv_upload: 'CV', csv_import: 'CSV', manual: 'Added manually' }

function useDebounced<T>(value: T, ms = 300) {
  const [v, setV] = useState(value)
  useEffect(() => { const t = setTimeout(() => setV(value), ms); return () => clearTimeout(t) }, [value, ms])
  return v
}

function DiscoveryInner() {
  const router = useRouter()
  const params = useSearchParams()
  const toast = useToast()
  const role = useAppStore((s) => s.currentJobRole)
  const [adding, setAdding] = useState(params.get('add') === '1')
  const [search, setSearch] = useState('')
  const [skills, setSkills] = useState<string[]>([])
  const [minExp, setMinExp] = useState('')
  const [maxExp, setMaxExp] = useState('')
  const [location, setLocation] = useState('')
  const [page, setPage] = useState(1)
  const q = useDebounced(search)
  const loc = useDebounced(location)

  useEffect(() => { setPage(1) }, [q, loc, skills, minExp, maxExp])

  const { data, isLoading, isFetching } = useQuery<Page>({
    queryKey: ['candidates', { q, loc, skills, minExp, maxExp, page }],
    queryFn: async () => (await api.get('/candidates', { params: {
      page, page_size: PAGE_SIZE, search: q || undefined, location: loc || undefined,
      skills: skills.length ? skills.join(',') : undefined,
      min_exp: minExp || undefined, max_exp: maxExp || undefined,
    } })).data,
    placeholderData: keepPreviousData,
  })
  const { data: skillCounts } = useQuery<{ skill: string; count: number }[]>({
    queryKey: ['candidate-skills'], queryFn: async () => (await api.get('/candidates/skills', { params: { limit: 12 } })).data,
  })
  const { data: evaluated } = useQuery<Evaluated[]>({
    queryKey: ['shortlist-map', role?.id], enabled: !!role,
    queryFn: async () => (await api.get(`/jobs/${role!.id}/shortlist`, { params: { limit: 1000 } })).data,
  })

  const scoreOf = useMemo(() => new Map((evaluated ?? []).map((e) => [e.candidate_id, e])), [evaluated])
  const items = useMemo(() => {
    const list = [...(data?.items ?? [])]
    return list.sort((a, b) => (scoreOf.get(b.id)?.overall_score ?? -1) - (scoreOf.get(a.id)?.overall_score ?? -1))
  }, [data, scoreOf])
  const topScore = items.length ? scoreOf.get(items[0].id)?.overall_score ?? 0 : 0
  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1
  const unscored = role ? items.filter((c) => !scoreOf.has(c.id)).length : 0
  const filters = [...skills.map((s) => ({ key: `s:${s}`, label: s, clear: () => setSkills(skills.filter((x) => x !== s)) })),
    ...(minExp || maxExp ? [{ key: 'exp', label: `${minExp || 0}–${maxExp || '∞'} yrs`, clear: () => { setMinExp(''); setMaxExp('') } }] : []),
    ...(loc ? [{ key: 'loc', label: loc, clear: () => setLocation('') }] : [])]

  const matchNow = async () => {
    if (!role) return
    try {
      await api.post(`/jobs/${role.id}/match`)
      toast.success({ title: 'Scoring started', message: `Matching your pool against ${role.title}.` })
    } catch (err) { toast.error({ title: 'Could not start scoring', message: apiError(err) }) }
  }

  return (
    <>
      <PageHeader title="Talent Discovery"
        badge={role && <Badge tone="info"><PulseDot className="bg-info" /> Ranked for {role.title}</Badge>}
        actions={<Button onClick={() => setAdding(true)} icon={<Upload className="h-3.5 w-3.5" />}>Add candidates</Button>} />

      <div className="grid gap-5 lg:grid-cols-[260px_1fr]">
        <Card className="h-fit space-y-5 p-5 lg:sticky lg:top-2">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted" />
            <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Name, role or company" className="pl-8" />
          </div>
          <div>
            <p className="label-caps mb-3">Skills in your pool</p>
            {!skillCounts?.length ? <p className="text-xs text-text-muted">Skills appear as you add candidates.</p> : (
              <div className="space-y-1.5">
                {skillCounts.map(({ skill, count }) => {
                  const on = skills.includes(skill)
                  return (
                    <button key={skill} onClick={() => setSkills(on ? skills.filter((s) => s !== skill) : [...skills, skill])}
                      className="flex w-full items-center gap-2 text-left">
                      <span className={cn('flex h-4 w-4 items-center justify-center rounded border-[1.5px] transition-colors',
                        on ? 'border-brand bg-brand/20' : 'border-border')}>
                        {on && <span className="h-2 w-2 rounded-sm bg-brand" />}
                      </span>
                      <span className="flex-1 text-[13px] text-text-primary">{skill}</span>
                      <span className="rounded-full border border-border bg-elevated px-1.5 text-[10px] text-text-muted">{count}</span>
                    </button>
                  )
                })}
              </div>
            )}
          </div>
          <div className="h-px bg-border" />
          <div>
            <p className="label-caps mb-3">Experience (years)</p>
            <div className="flex items-center gap-2">
              <Input type="number" min={0} value={minExp} onChange={(e) => setMinExp(e.target.value)} placeholder="Min" />
              <span className="text-text-muted">–</span>
              <Input type="number" min={0} value={maxExp} onChange={(e) => setMaxExp(e.target.value)} placeholder="Max" />
            </div>
          </div>
          <div>
            <p className="label-caps mb-3">Location</p>
            <Input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="City or Remote" />
          </div>
          {filters.length > 0 && <Button variant="ghost" className="w-full" onClick={() => { setSkills([]); setMinExp(''); setMaxExp(''); setLocation(''); setSearch('') }}>Clear all</Button>}
        </Card>

        <div className="min-w-0">
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <span className="text-[15px] font-semibold text-text-primary">
              {data ? `${data.total.toLocaleString()} candidate${data.total === 1 ? '' : 's'}` : 'Loading…'}
            </span>
            {role && <Badge tone="info"><Brain className="h-3 w-3" /> Sorted by fit for this role</Badge>}
            {filters.map((f) => (
              <span key={f.key} className="flex items-center gap-1.5 rounded-full border border-info/40 bg-info/10 px-3 py-1 text-xs font-medium text-text-primary">
                {f.label}<button onClick={f.clear} aria-label={`Remove ${f.label}`} className="text-text-muted hover:text-text-primary"><X className="h-3 w-3" /></button>
              </span>
            ))}
            {role && unscored > 0 && (
              <Button size="sm" variant="secondary" className="ml-auto" onClick={matchNow} icon={<Sparkles className="h-3.5 w-3.5" />}>
                Score {unscored} new for {role.title}
              </Button>
            )}
          </div>

          {isLoading ? (
            <div className="grid gap-4 sm:grid-cols-2 2xl:grid-cols-3">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-44 rounded-xl" />)}</div>
          ) : !items.length ? (
            <Card>
              {data?.total === 0 && !filters.length && !q ? (
                <Empty icon={<Users className="h-5 w-5" />} title="Your talent pool is empty"
                  body="Upload CVs or import a CSV. ARIA extracts skills and experience and ranks everyone against your roles."
                  action={<Button onClick={() => setAdding(true)} icon={<Upload className="h-3.5 w-3.5" />}>Add candidates</Button>} />
              ) : <Empty icon={<Search className="h-5 w-5" />} title="No candidates match these filters" body="Try removing a filter." />}
            </Card>
          ) : (
            <div className={cn('grid gap-4 sm:grid-cols-2 2xl:grid-cols-3 transition-opacity', isFetching && 'opacity-70')}>
              {items.map((c) => {
                const ev = scoreOf.get(c.id)
                const top = !!ev && ev.overall_score === topScore && topScore >= 80
                const tone = ev ? scoreTone(ev.overall_score) : 'neutral'
                return (
                  <button key={c.id} onClick={() => router.push(`/candidates/${c.id}`)}
                    className={cn('card group relative overflow-hidden p-4 text-left transition-all hover:border-border-strong hover:shadow-card',
                      top && 'border-brand shadow-brand')}>
                    {top && (
                      <span className="absolute left-0 top-0 flex items-center gap-1 rounded-br-lg border-b border-r border-brand/40 bg-brand/20 px-2.5 py-1 text-[10px] font-bold text-brand-soft">
                        <Zap className="h-2.5 w-2.5" /> ARIA top pick
                      </span>
                    )}
                    <div className={cn('flex items-start gap-3', top && 'mt-6')}>
                      <Avatar name={c.full_name} size={40} />
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-sm font-bold text-text-primary">{c.full_name}</p>
                        <p className="truncate text-xs text-text-secondary">{c.current_role || 'Role not set'}</p>
                        {c.current_company && <p className="truncate text-[11px] text-text-muted">@ {c.current_company}</p>}
                      </div>
                      {ev ? (
                        <span className={cn('num flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full border-[1.5px] text-xs font-bold',
                          tone === 'brand' ? 'border-brand bg-brand/15 text-brand-soft' : tone === 'info' ? 'border-info bg-info/10 text-info'
                            : tone === 'warning' ? 'border-warning bg-warning/10 text-warning' : 'border-danger bg-danger/10 text-danger')}
                          title="Match score for the selected role">{Math.round(ev.overall_score)}</span>
                      ) : role ? <span className="text-[10px] font-medium text-text-muted">not scored</span> : null}
                    </div>
                    <div className="mt-3 flex min-h-[22px] flex-wrap gap-1.5">
                      {c.skills.slice(0, 5).map((s) => <SkillPill key={s}>{s}</SkillPill>)}
                      {c.skills.length > 5 && <span className="text-[11px] text-text-muted">+{c.skills.length - 5}</span>}
                    </div>
                    <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-text-secondary">
                      <span>{c.years_experience ? `${c.years_experience} yrs exp` : 'Experience unknown'}</span>
                      {c.location && <><span className="text-border">·</span><span className="flex items-center gap-0.5"><MapPin className="h-2.5 w-2.5" />{c.location}</span></>}
                      <span className="text-border">·</span><span className="text-text-muted">{SOURCE[c.source] ?? c.source}</span>
                    </div>
                  </button>
                )
              })}
            </div>
          )}

          {data && totalPages > 1 && (
            <div className="mt-6 flex items-center justify-between border-t border-border pt-4">
              <span className="text-xs text-text-muted">Page {page} of {totalPages}</span>
              <div className="flex gap-2">
                <Button size="sm" variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)} icon={<ChevronLeft className="h-3.5 w-3.5" />}>Previous</Button>
                <Button size="sm" variant="ghost" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>Next <ChevronRight className="h-3.5 w-3.5" /></Button>
              </div>
            </div>
          )}
        </div>
      </div>

      <AddCandidatesModal open={adding} onClose={() => { setAdding(false); if (params.get('add')) router.replace('/discovery') }} />
    </>
  )
}

export default function DiscoveryPage() {
  return <Suspense fallback={null}><DiscoveryInner /></Suspense>
}
