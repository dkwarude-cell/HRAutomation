'use client'
import { useRouter } from 'next/navigation'
import { Eye, Plus, MapPin, Building2, Clock } from 'lucide-react'
import MatchScoreGauge from './MatchScoreGauge'
import SkillBadge from './SkillBadge'
import { formatTimeAgo } from '@/lib/utils'

interface CandidateCardProps {
  id: string
  full_name: string
  current_role?: string
  current_company?: string
  location?: string
  years_experience: number
  skills: string[]
  last_active?: string
  assessment_score: number
  matchScore?: number
}

export default function CandidateCard({
  id, full_name, current_role, current_company, location,
  years_experience, skills, last_active, assessment_score, matchScore,
}: CandidateCardProps) {
  const router = useRouter()
  const score = matchScore ?? assessment_score

  return (
    <div className="bg-card border border-border rounded-xl p-4 group relative hover:border-purple-600/50 transition-all hover:shadow-purple">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-purple-600/30 flex items-center justify-center flex-shrink-0">
            <span className="text-purple-300 font-bold text-sm">
              {full_name.charAt(0)}
            </span>
          </div>
          <div>
            <p className="text-text-primary font-semibold text-sm">{full_name}</p>
            <p className="text-text-muted text-xs">
              {current_role}{current_company ? ` · ${current_company}` : ''}
            </p>
          </div>
        </div>
        <MatchScoreGauge score={score} size={56} />
      </div>

      <div className="flex items-center gap-3 mb-3 text-xs text-text-muted">
        {location && (
          <span className="flex items-center gap-1">
            <MapPin className="w-3 h-3" />
            {location}
          </span>
        )}
        <span className="flex items-center gap-1">
          <Clock className="w-3 h-3" />
          {years_experience}y exp
        </span>
        {last_active && (
          <span className="ml-auto text-[10px]">
            Active {formatTimeAgo(last_active)}
          </span>
        )}
      </div>

      <div className="flex flex-wrap gap-1">
        {skills.slice(0, 4).map((skill) => (
          <SkillBadge key={skill} skill={skill} />
        ))}
        {skills.length > 4 && (
          <span className="text-[10px] text-text-muted px-2 py-0.5 bg-elevated rounded">
            +{skills.length - 4}
          </span>
        )}
      </div>

      <div className="absolute inset-0 rounded-xl bg-background/90 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center gap-3">
        <button
          onClick={() => router.push(`/candidates/${id}`)}
          className="flex items-center gap-2 bg-purple-600 hover:bg-purple-700 text-white text-sm px-4 py-2 rounded-lg transition-colors"
        >
          <Eye className="w-4 h-4" />
          Quick View
        </button>
        <button className="flex items-center gap-2 bg-elevated border border-border hover:border-purple-600/50 text-text-primary text-sm px-4 py-2 rounded-lg transition-colors">
          <Plus className="w-4 h-4" />
          Shortlist
        </button>
      </div>
    </div>
  )
}
