import { formatDistanceToNowStrict, parseISO } from 'date-fns'

type Tone = 'brand' | 'info' | 'success' | 'warning' | 'danger' | 'critical' | 'neutral'

export function ago(date?: string | null): string {
  if (!date) return 'never'
  try {
    return formatDistanceToNowStrict(parseISO(date), { addSuffix: true })
  } catch {
    return ''
  }
}

export function durationLabel(hours: number | null | undefined): string {
  if (hours === null || hours === undefined) return '—'
  if (hours < 1) return `${Math.max(1, Math.round(hours * 60))}m`
  if (hours < 48) return `${hours.toFixed(1)}h`
  return `${(hours / 24).toFixed(1)}d`
}

export function pct(part: number, whole: number): string {
  return whole > 0 ? `${Math.round((part / whole) * 100)}%` : '—'
}

export const EVALUATION_STATUS: Record<string, { label: string; tone: Tone }> = {
  shortlisted: { label: 'Ready to review', tone: 'info' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'neutral' },
  pending: { label: 'Below threshold', tone: 'neutral' },
  interested: { label: 'Interested', tone: 'success' },
}

export const MESSAGE_STATUS: Record<string, { label: string; tone: Tone }> = {
  draft: { label: 'Draft', tone: 'neutral' },
  approved: { label: 'Approved', tone: 'brand' },
  sent: { label: 'Sent', tone: 'info' },
  opened: { label: 'Opened', tone: 'info' },
  replied: { label: 'Replied', tone: 'success' },
  bounced: { label: 'Bounced', tone: 'danger' },
  opted_out: { label: 'Opted out', tone: 'critical' },
}

interface AgentMeta { tone: Tone; dot: string; text: string; blurb: string }

export const AGENTS: Record<string, AgentMeta> = {
  Scout: { tone: 'info', dot: 'bg-info', text: 'text-info', blurb: 'Finds and ranks matching candidates' },
  Evaluator: { tone: 'brand', dot: 'bg-brand', text: 'text-brand-soft', blurb: 'Scores candidates on 5 dimensions' },
  Engager: { tone: 'success', dot: 'bg-success', text: 'text-success', blurb: 'Drafts personalised outreach' },
  Predictor: { tone: 'danger', dot: 'bg-danger', text: 'text-danger', blurb: 'Forecasts upcoming hiring needs' },
  Orchestrator: { tone: 'neutral', dot: 'bg-text-muted', text: 'text-text-muted', blurb: 'Runs the pipeline' },
}

export function agentMeta(name: string): AgentMeta {
  return AGENTS[name] ?? AGENTS.Orchestrator
}

export const REJECT_REASONS = [
  { value: 'skills_mismatch', label: 'Skills don’t match', dimension: 'Technical' },
  { value: 'not_enough_experience', label: 'Not enough experience', dimension: 'Experience' },
  { value: 'overqualified', label: 'Overqualified', dimension: 'Experience' },
  { value: 'culture_mismatch', label: 'Working style mismatch', dimension: 'Culture' },
  { value: 'low_assessment', label: 'Weak assessment result', dimension: 'Assessment' },
  { value: 'unavailable', label: 'Not available', dimension: 'Availability' },
] as const
