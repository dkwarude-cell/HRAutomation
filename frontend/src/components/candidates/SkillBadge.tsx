'use client'

interface SkillBadgeProps {
  skill: string
  variant?: 'default' | 'highlight' | 'muted'
}

const SKILL_COLORS: Record<string, string> = {
  Python: '#3776AB',
  Go: '#00ADD8',
  Java: '#ED8B00',
  'Node.js': '#339933',
  React: '#61DAFB',
  TypeScript: '#3178C6',
  Kubernetes: '#326CE5',
  Docker: '#2496ED',
  AWS: '#FF9900',
  PostgreSQL: '#336791',
  Redis: '#DC382D',
  Kafka: '#231F20',
  TensorFlow: '#FF6F00',
  PyTorch: '#EE4C2C',
  Spark: '#E25A1C',
}

export default function SkillBadge({ skill, variant = 'default' }: SkillBadgeProps) {
  const brandColor = SKILL_COLORS[skill]

  if (variant === 'highlight' && brandColor) {
    return (
      <span
        className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium"
        style={{
          backgroundColor: `${brandColor}20`,
          color: brandColor,
          border: `1px solid ${brandColor}40`,
        }}
      >
        {skill}
      </span>
    )
  }

  if (variant === 'muted') {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-elevated text-text-muted border border-border">
        {skill}
      </span>
    )
  }

  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-purple-600/20 text-purple-300 border border-purple-600/30">
      {skill}
    </span>
  )
}
