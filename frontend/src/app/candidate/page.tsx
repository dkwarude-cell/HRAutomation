'use client'
import { useEffect, useState, Suspense } from 'react'
import { useSearchParams } from 'next/navigation'
import { Sparkles, MapPin, Briefcase, ChevronRight, Heart, Check } from 'lucide-react'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'

interface Opportunity {
  id: string
  overall_score: number
  status: string
  llm_summary?: string
  llm_recommendation?: string
  job_role_id: string
}

function CandidatePortal() {
  const params = useSearchParams()
  const candidateId = params.get('candidate_id')
  const toast = useToast()

  const [opps, setOpps] = useState<Opportunity[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!candidateId) {
      setLoading(false)
      return
    }
    api.get('/candidate/opportunities', { params: { candidate_id: candidateId } })
      .then((r) => setOpps(r.data || []))
      .catch(() => setOpps([]))
      .finally(() => setLoading(false))
  }, [candidateId])

  const expressInterest = async (evalId: string) => {
    try {
      await api.post('/candidate/express-interest', null, { params: { evaluation_id: evalId } })
      setOpps((prev) => prev.map((o) => (o.id === evalId ? { ...o, status: 'interested' } : o)))
      toast.success('Interest sent! The recruiter will reach out.')
    } catch {
      toast.error('Failed to express interest')
    }
  }

  if (!candidateId) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center p-6">
        <div className="text-center">
          <p className="text-text-primary text-lg font-semibold">Missing candidate ID</p>
          <p className="text-text-muted text-sm mt-1">Use the link your recruiter shared.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Mobile-first header */}
      <header className="sticky top-0 z-10 bg-card border-b border-border px-4 py-4 backdrop-blur-md">
        <div className="max-w-md mx-auto flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-purple-400" />
          <h1 className="text-text-primary font-bold">Your opportunities</h1>
        </div>
      </header>

      <main className="max-w-md mx-auto px-4 py-6 space-y-4 pb-20">
        {loading && <p className="text-center text-text-muted text-sm py-8">Loading...</p>}
        {!loading && opps.length === 0 && (
          <div className="text-center py-12">
            <Briefcase className="w-10 h-10 text-text-muted mx-auto mb-3" />
            <p className="text-text-primary font-semibold">No opportunities yet</p>
            <p className="text-text-muted text-sm mt-1">Check back soon — ARIA is matching you to roles.</p>
          </div>
        )}

        {opps.map((opp) => (
          <div key={opp.id} className="bg-card border border-border rounded-xl p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <div className="w-10 h-10 rounded-full bg-purple-600/30 flex items-center justify-center">
                  <span className="text-purple-300 font-bold text-sm">{Math.round(opp.overall_score)}</span>
                </div>
                <div>
                  <p className="text-text-muted text-[10px] uppercase tracking-wider">Match score</p>
                  <p className="text-text-primary text-sm font-semibold">{Math.round(opp.overall_score)}/100</p>
                </div>
              </div>
              {opp.status === 'interested' && (
                <span className="inline-flex items-center gap-1 px-2 py-1 bg-green-500/20 text-green-300 text-xs rounded border border-green-500/30">
                  <Check className="w-3 h-3" /> Interested
                </span>
              )}
            </div>

            {opp.llm_summary && (
              <p className="text-text-secondary text-sm leading-relaxed mb-3">{opp.llm_summary}</p>
            )}
            {opp.llm_recommendation && (
              <div className="bg-elevated rounded-lg p-3 text-text-muted text-xs mb-3">
                <p className="text-purple-300 font-semibold mb-1">Why we matched you</p>
                {opp.llm_recommendation}
              </div>
            )}

            <button
              onClick={() => expressInterest(opp.id)}
              disabled={opp.status === 'interested'}
              className="w-full px-4 py-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-60 text-white rounded-lg font-medium inline-flex items-center justify-center gap-2 text-sm"
            >
              <Heart className="w-4 h-4" />
              {opp.status === 'interested' ? 'Interest sent' : 'I’m interested'}
            </button>
          </div>
        ))}
      </main>
    </div>
  )
}

export default function CandidatePortalPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-background" />}>
      <CandidatePortal />
    </Suspense>
  )
}
