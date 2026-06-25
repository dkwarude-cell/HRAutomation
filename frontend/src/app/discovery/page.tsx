'use client'
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search, SlidersHorizontal, X } from 'lucide-react'
import api from '@/lib/api'
import CandidateCard from '@/components/candidates/CandidateCard'

const SKILL_OPTIONS = ['Python', 'Go', 'Java', 'Node.js', 'React', 'TypeScript', 'AWS', 'Kubernetes', 'Docker', 'Kafka', 'TensorFlow', 'PyTorch', 'Spark', 'PostgreSQL', 'Redis']

interface Candidate {
  id: string
  full_name: string
  current_role?: string
  current_company?: string
  location?: string
  years_experience: number
  skills: string[]
  last_active?: string
  assessment_score: number
}

interface CandidateList {
  total: number
  page: number
  page_size: number
  items: Candidate[]
}

export default function DiscoveryPage() {
  const [search, setSearch] = useState('')
  const [selectedSkills, setSelectedSkills] = useState<string[]>([])
  const [minExp, setMinExp] = useState('')
  const [maxExp, setMaxExp] = useState('')
  const [location, setLocation] = useState('')
  const [page, setPage] = useState(1)
  const [showFilters, setShowFilters] = useState(true)

  const params = new URLSearchParams()
  if (search) params.set('search', search)
  if (selectedSkills.length) params.set('skills', selectedSkills.join(','))
  if (minExp) params.set('min_exp', minExp)
  if (maxExp) params.set('max_exp', maxExp)
  if (location) params.set('location', location)
  params.set('page', page.toString())
  params.set('page_size', '20')

  const { data, isLoading } = useQuery<CandidateList>({
    queryKey: ['candidates', search, selectedSkills, minExp, maxExp, location, page],
    queryFn: async () => {
      const res = await api.get(`/candidates?${params.toString()}`)
      return res.data
    },
    staleTime: 10000,
  })

  const toggleSkill = (skill: string) => {
    setSelectedSkills((prev) =>
      prev.includes(skill) ? prev.filter((s) => s !== skill) : [...prev, skill]
    )
    setPage(1)
  }

  const clearFilters = () => {
    setSearch('')
    setSelectedSkills([])
    setMinExp('')
    setMaxExp('')
    setLocation('')
    setPage(1)
  }

  return (
    <div className="flex gap-5 h-full max-w-[1400px]">
      {showFilters && (
        <div className="w-64 flex-shrink-0 bg-card border border-border rounded-xl p-5 h-fit sticky top-0">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-text-primary font-semibold text-sm">Filters</h3>
            <button onClick={clearFilters} className="text-text-muted text-xs hover:text-text-secondary transition-colors">
              Clear all
            </button>
          </div>

          <div className="space-y-5">
            <div>
              <label className="text-text-secondary text-xs font-medium mb-2 block">Skills</label>
              <div className="flex flex-wrap gap-1.5">
                {SKILL_OPTIONS.map((skill) => (
                  <button
                    key={skill}
                    onClick={() => toggleSkill(skill)}
                    className={`text-xs px-2 py-1 rounded transition-colors ${
                      selectedSkills.includes(skill)
                        ? 'bg-purple-600/30 text-purple-300 border border-purple-600/50'
                        : 'bg-elevated text-text-muted border border-border hover:border-purple-600/30'
                    }`}
                  >
                    {skill}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-text-secondary text-xs font-medium mb-2 block">Experience (years)</label>
              <div className="flex items-center gap-2">
                <input
                  type="number"
                  placeholder="Min"
                  value={minExp}
                  onChange={(e) => { setMinExp(e.target.value); setPage(1) }}
                  className="flex-1 bg-elevated border border-border rounded-lg px-3 py-1.5 text-text-primary text-xs focus:outline-none focus:border-purple-600"
                />
                <span className="text-text-muted text-xs">—</span>
                <input
                  type="number"
                  placeholder="Max"
                  value={maxExp}
                  onChange={(e) => { setMaxExp(e.target.value); setPage(1) }}
                  className="flex-1 bg-elevated border border-border rounded-lg px-3 py-1.5 text-text-primary text-xs focus:outline-none focus:border-purple-600"
                />
              </div>
            </div>

            <div>
              <label className="text-text-secondary text-xs font-medium mb-2 block">Location</label>
              <input
                type="text"
                placeholder="e.g. Bengaluru"
                value={location}
                onChange={(e) => { setLocation(e.target.value); setPage(1) }}
                className="w-full bg-elevated border border-border rounded-lg px-3 py-1.5 text-text-primary placeholder:text-text-muted text-xs focus:outline-none focus:border-purple-600"
              />
            </div>
          </div>
        </div>
      )}

      <div className="flex-1">
        <div className="flex items-center gap-3 mb-5">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted" />
            <input
              type="text"
              placeholder="Search candidates by name, company, or role..."
              value={search}
              onChange={(e) => { setSearch(e.target.value); setPage(1) }}
              className="w-full bg-card border border-border rounded-xl pl-10 pr-4 py-2.5 text-text-primary placeholder:text-text-muted text-sm focus:outline-none focus:border-purple-600"
            />
          </div>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm border transition-colors ${
              showFilters ? 'bg-purple-600/20 text-purple-300 border-purple-600/40' : 'bg-card text-text-secondary border-border hover:border-purple-600/30'
            }`}
          >
            <SlidersHorizontal className="w-4 h-4" />
            Filters
            {selectedSkills.length > 0 && (
              <span className="bg-purple-600 text-white text-xs rounded-full w-4 h-4 flex items-center justify-center">
                {selectedSkills.length}
              </span>
            )}
          </button>
        </div>

        <div className="flex items-center justify-between mb-4">
          <p className="text-text-muted text-sm">
            {isLoading ? 'Loading...' : `${data?.total ?? 0} candidates found`}
          </p>
        </div>

        {isLoading ? (
          <div className="grid grid-cols-3 gap-4">
            {[...Array(12)].map((_, i) => (
              <div key={i} className="h-48 bg-card border border-border rounded-xl animate-pulse" />
            ))}
          </div>
        ) : (
          <>
            <div className="grid grid-cols-3 gap-4">
              {data?.items.map((candidate) => (
                <CandidateCard key={candidate.id} {...candidate} />
              ))}
              {data?.items.length === 0 && (
                <div className="col-span-3 text-center py-16 text-text-muted">
                  No candidates found matching your filters.
                </div>
              )}
            </div>

            {data && data.total > data.page_size && (
              <div className="flex items-center justify-center gap-3 mt-6">
                <button
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  disabled={page === 1}
                  className="px-4 py-2 text-sm bg-card border border-border rounded-lg text-text-secondary hover:text-text-primary disabled:opacity-40 transition-colors"
                >
                  Previous
                </button>
                <span className="text-text-muted text-sm">
                  Page {page} of {Math.ceil(data.total / data.page_size)}
                </span>
                <button
                  onClick={() => setPage((p) => p + 1)}
                  disabled={page * data.page_size >= data.total}
                  className="px-4 py-2 text-sm bg-card border border-border rounded-lg text-text-secondary hover:text-text-primary disabled:opacity-40 transition-colors"
                >
                  Next
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
