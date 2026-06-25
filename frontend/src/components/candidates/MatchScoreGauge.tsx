'use client'
import { getScoreColor, formatScore } from '@/lib/utils'

interface MatchScoreGaugeProps {
  score: number
  size?: number
}

export default function MatchScoreGauge({ score, size = 80 }: MatchScoreGaugeProps) {
  const color = getScoreColor(score)
  const radius = (size - 12) / 2
  const circ = 2 * Math.PI * radius
  const pct = Math.min(100, Math.max(0, score)) / 100
  const dashOffset = circ * (1 - pct)

  return (
    <div className="relative flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          stroke="#2A2550" strokeWidth="6" fill="none"
        />
        <circle
          cx={size / 2} cy={size / 2} r={radius}
          stroke={color} strokeWidth="6" fill="none"
          strokeDasharray={circ}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.8s ease' }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-xl font-bold leading-none" style={{ color }}>
          {formatScore(score)}
        </span>
        <span className="text-[9px] text-text-muted mt-0.5 uppercase tracking-wide">Match</span>
      </div>
    </div>
  )
}
