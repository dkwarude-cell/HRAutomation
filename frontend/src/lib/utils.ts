import { type ClassValue, clsx } from 'clsx'
import { formatDistanceToNow, format, parseISO } from 'date-fns'

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs)
}

export function formatTimeAgo(date: string | Date): string {
  const d = typeof date === 'string' ? parseISO(date) : date
  try {
    return formatDistanceToNow(d, { addSuffix: true })
  } catch {
    return 'recently'
  }
}

export function formatDate(date: string | Date): string {
  const d = typeof date === 'string' ? parseISO(date) : date
  try {
    return format(d, 'MMM d, yyyy')
  } catch {
    return ''
  }
}

export function formatScore(score: number): string {
  return Math.round(score).toString()
}

export function getScoreColor(score: number): string {
  if (score >= 85) return '#4ADE80'
  if (score >= 70) return '#7C3AED'
  if (score >= 55) return '#FACC15'
  return '#F87171'
}

export function getScoreLabel(score: number): string {
  if (score >= 85) return 'Excellent'
  if (score >= 70) return 'Strong'
  if (score >= 55) return 'Good'
  return 'Fair'
}

export function getAgentColor(agent: string): string {
  const colors: Record<string, string> = {
    Scout: '#22D3EE',
    Evaluator: '#7C3AED',
    Engager: '#EC4899',
    Predictor: '#FACC15',
    Orchestrator: '#4ADE80',
  }
  return colors[agent] || '#A09DC0'
}

export function truncate(str: string, maxLen: number): string {
  if (str.length <= maxLen) return str
  return str.slice(0, maxLen) + '...'
}
