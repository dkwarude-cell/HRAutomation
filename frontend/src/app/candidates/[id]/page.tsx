'use client'
import { useParams, useRouter } from 'next/navigation'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, MapPin, Building2, Clock, Linkedin, Github, Globe, CheckCircle, XCircle, Mail } from 'lucide-react'
import api from '@/lib/api'
import MatchScoreGauge from '@/components/candidates/MatchScoreGauge'
import SkillBadge from '@/components/candidates/SkillBadge'
import { getScoreColor, formatDate, formatTimeAgo } from '@/lib/utils'

interface Candidate {
  id: string
  full_name: string
  email?: string
  phone?: string
  location?: string
  current_role?: string
  current_company?: string
  years_experience: number
  skills: string[]
  bio?: string
  linkedin_url?: string
  github_url?: string
  portfolio_url?: string
  assessment_score: number
  activity_score: number
  last_active?: string
  status: string
  created_at: string
}

interface Evaluation {
  id: string
  overall_score: number
  technical_score: number
  experience_score: number
  culture_score: number
  assessment_score: number
  availability_score: number
  similarity_score: number
  dimension_breakdown: Record<string, number>
  llm_summary?: string
  llm_recommendation?: string
  status: string
  created_at: string
}

function DimensionBar({ label, value }: { label: string; value: number }) {
  const color = getScoreColor(value)
  return (
    <div>
      <div className="flex items-center justify-between mb-1">
        <span className="text-text-secondary text-xs">{label}</span>
        <span className="text-xs font-semibold" style={{ color }}>{Math.round(value)}</span>
      </div>
      <div className="h-1.5 bg-elevated rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${value}%`, backgroundColor: color }}
        />
      </div>
    </div>
  )
}

export default function CandidateProfilePage() {
  const params = useParams()
  const router = useRouter()
  const candidateId = params.id as string

  const { data: candidate, isLoading } = useQuery<Candidate>({
    queryKey: ['candidate', candidateId],
    queryFn: async () => {
      const res = await api.get(`/candidates/${candidateId}`)
      return res.data
    },
  })

  const { data: evaluations } = useQuery<Evaluation[]>({
    queryKey: ['candidate-evaluations', candidateId],
    queryFn: async () => {
      const res = await api.get(`/candidates/${candidateId}/evaluation`)
      return res.data
    },
    enabled: !!candidateId,
  })

  const topEval = evaluations?.[0]

  const handleApprove = async () => {
    if (!topEval) return
    await api.patch(`/evaluations/${topEval.id}/approve`)
  }

  const handleReject = async () => {
    if (!topEval) return
    await api.patch(`/evaluations/${topEval.id}/reject`)
  }

  if (isLoading) {
    return (
      <div className="max-w-[1200px]">
        <div className="h-96 bg-card border border-border rounded-xl animate-pulse" />
      </div>
    )
  }

  if (!candidate) return <div className="text-text-muted">Candidate not found</div>

  return (
    <div className="max-w-[1200px] space-y-5">
      <button
        onClick={() => router.back()}
        className="flex items-center gap-2 text-text-muted hover:text-text-primary text-sm transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        Back
      </button>

      <div className="grid grid-cols-[320px_1fr] gap-5">
        <div className="space-y-4">
          <div className="bg-card border border-border rounded-xl p-5">
            <div className="flex flex-col items-center text-center mb-5">
              <div className="w-20 h-20 rounded-full bg-purple-600/30 flex items-center justify-center mb-3">
                <span className="text-purple-300 text-3xl font-bold">
                  {candidate.full_name.charAt(0)}
                </span>
              </div>
              <h2 className="text-text-primary font-bold text-lg">{candidate.full_name}</h2>
              <p className="text-text-secondary text-sm mt-0.5">{candidate.current_role}</p>
              <p className="text-text-muted text-xs flex items-center gap-1 mt-0.5">
                <Building2 className="w-3 h-3" />
                {candidate.current_company}
              </p>
            </div>

            {topEval && (
              <div className="flex justify-center mb-5">
                <MatchScoreGauge score={topEval.overall_score} size={96} />
              </div>
            )}

            {topEval && (
              <div className="space-y-2.5 mb-5">
                <DimensionBar label="Technical" value={topEval.technical_score} />
                <DimensionBar label="Experience" value={topEval.experience_score} />
                <DimensionBar label="Culture Fit" value={topEval.culture_score} />
                <DimensionBar label="Assessment" value={topEval.assessment_score} />
                <DimensionBar label="Availability" value={topEval.availability_score} />
              </div>
            )}

            <div className="space-y-2 text-sm border-t border-border pt-4">
              {candidate.location && (
                <div className="flex items-center gap-2 text-text-secondary">
                  <MapPin className="w-4 h-4 text-text-muted" />
                  {candidate.location}
                </div>
              )}
              <div className="flex items-center gap-2 text-text-secondary">
                <Clock className="w-4 h-4 text-text-muted" />
                {candidate.years_experience} years experience
              </div>
              {candidate.email && (
                <div className="flex items-center gap-2 text-text-secondary">
                  <Mail className="w-4 h-4 text-text-muted" />
                  <a href={`mailto:${candidate.email}`} className="hover:text-purple-400 transition-colors truncate text-xs">
                    {candidate.email}
                  </a>
                </div>
              )}
              {candidate.linkedin_url && (
                <a href={candidate.linkedin_url} target="_blank" rel="noopener noreferrer"
                  className="flex items-center gap-2 text-text-muted hover:text-purple-400 transition-colors">
                  <Linkedin className="w-4 h-4" />
                  <span className="text-xs">LinkedIn</span>
                </a>
              )}
              {candidate.github_url && (
                <a href={candidate.github_url} target="_blank" rel="noopener noreferrer"
                  className="flex items-center gap-2 text-text-muted hover:text-purple-400 transition-colors">
                  <Github className="w-4 h-4" />
                  <span className="text-xs">GitHub</span>
                </a>
              )}
            </div>

            {topEval && (
              <div className="mt-5 space-y-2">
                <button
                  onClick={handleApprove}
                  className="w-full flex items-center justify-center gap-2 bg-green-500/20 hover:bg-green-500/30 text-green-400 border border-green-500/30 py-2 rounded-lg text-sm font-medium transition-colors"
                >
                  <CheckCircle className="w-4 h-4" />
                  Approve & Outreach
                </button>
                <button
                  onClick={handleReject}
                  className="w-full flex items-center justify-center gap-2 bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/20 py-2 rounded-lg text-sm font-medium transition-colors"
                >
                  <XCircle className="w-4 h-4" />
                  Reject
                </button>
              </div>
            )}

            {topEval?.llm_recommendation && (
              <div className="mt-4 p-3 bg-purple-600/10 border border-purple-600/20 rounded-lg">
                <p className="text-purple-300 text-xs font-semibold mb-1">ARIA Recommendation</p>
                <p className="text-text-secondary text-xs leading-relaxed">{topEval.llm_recommendation}</p>
              </div>
            )}
          </div>
        </div>

        <div className="space-y-4">
          {candidate.bio && (
            <div className="bg-card border border-border rounded-xl p-5">
              <h3 className="text-text-primary font-semibold mb-3">About</h3>
              <p className="text-text-secondary text-sm leading-relaxed">{candidate.bio}</p>
            </div>
          )}

          <div className="bg-card border border-border rounded-xl p-5">
            <h3 className="text-text-primary font-semibold mb-3">Skills</h3>
            <div className="flex flex-wrap gap-2">
              {candidate.skills.map((skill) => (
                <SkillBadge key={skill} skill={skill} variant="highlight" />
              ))}
            </div>
          </div>

          {topEval?.llm_summary && (
            <div className="bg-card border border-border rounded-xl p-5">
              <h3 className="text-text-primary font-semibold mb-3">ARIA Evaluation Summary</h3>
              <p className="text-text-secondary text-sm leading-relaxed">{topEval.llm_summary}</p>
            </div>
          )}

          {evaluations && evaluations.length > 0 && (
            <div className="bg-card border border-border rounded-xl p-5">
              <h3 className="text-text-primary font-semibold mb-4">Evaluation History</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-text-muted text-xs border-b border-border">
                      <th className="text-left pb-3 font-medium">Overall</th>
                      <th className="text-left pb-3 font-medium">Technical</th>
                      <th className="text-left pb-3 font-medium">Experience</th>
                      <th className="text-left pb-3 font-medium">Culture</th>
                      <th className="text-left pb-3 font-medium">Similarity</th>
                      <th className="text-left pb-3 font-medium">Status</th>
                      <th className="text-right pb-3 font-medium">Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {evaluations.map((ev) => (
                      <tr key={ev.id} className="border-b border-border/40">
                        {[
                          ev.overall_score,
                          ev.technical_score,
                          ev.experience_score,
                          ev.culture_score,
                        ].map((score, i) => (
                          <td key={i} className="py-3">
                            <span className="font-semibold" style={{ color: getScoreColor(score) }}>
                              {Math.round(score)}
                            </span>
                          </td>
                        ))}
                        <td className="py-3 text-text-secondary text-xs">
                          {(ev.similarity_score * 100).toFixed(0)}%
                        </td>
                        <td className="py-3">
                          <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                            ev.status === 'shortlisted' ? 'bg-green-400/10 text-green-400' :
                            ev.status === 'approved' ? 'bg-purple-400/10 text-purple-400' :
                            ev.status === 'rejected' ? 'bg-red-400/10 text-red-400' :
                            'bg-yellow-400/10 text-yellow-400'
                          }`}>
                            {ev.status}
                          </span>
                        </td>
                        <td className="py-3 text-right text-text-muted text-xs">
                          {formatDate(ev.created_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
