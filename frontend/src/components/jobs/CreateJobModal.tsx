'use client'
import { useEffect, useState } from 'react'
import { X, ChevronRight, ChevronLeft, Sparkles, Briefcase, Target, Rocket } from 'lucide-react'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'

interface Props {
  open: boolean
  onClose: () => void
  onCreated?: (jobId: string) => void
}

interface JobDraft {
  title: string
  department: string
  description: string
  location: string
  required_skills: string[]
  min_experience: number
  max_experience: number
  status: 'active' | 'draft'
  auto_run_scout: boolean
  auto_run_evaluator: boolean
}

const emptyDraft: JobDraft = {
  title: '',
  department: '',
  description: '',
  location: '',
  required_skills: [],
  min_experience: 0,
  max_experience: 10,
  status: 'active',
  auto_run_scout: true,
  auto_run_evaluator: true,
}

export default function CreateJobModal({ open, onClose, onCreated }: Props) {
  const toast = useToast()
  const [step, setStep] = useState(1)
  const [draft, setDraft] = useState<JobDraft>(emptyDraft)
  const [skillInput, setSkillInput] = useState('')
  const [taxonomy, setTaxonomy] = useState<string[]>([])
  const [preview, setPreview] = useState<{ estimated_matches: number } | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!open) {
      setStep(1)
      setDraft(emptyDraft)
      setPreview(null)
    } else {
      api.get('/jobs/skills-taxonomy').then((r) => setTaxonomy(r.data.skills || [])).catch(() => {})
    }
  }, [open])

  useEffect(() => {
    if (step === 2 && draft.required_skills.length > 0) {
      const t = setTimeout(() => {
        api.get('/jobs/preview', {
          params: {
            skills: draft.required_skills.join(','),
            experience_min: draft.min_experience,
            experience_max: draft.max_experience,
          },
        }).then((r) => setPreview(r.data)).catch(() => {})
      }, 300)
      return () => clearTimeout(t)
    }
  }, [step, draft.required_skills, draft.min_experience, draft.max_experience])

  if (!open) return null

  const addSkill = (s: string) => {
    const v = s.trim()
    if (v && !draft.required_skills.includes(v)) {
      setDraft({ ...draft, required_skills: [...draft.required_skills, v] })
    }
    setSkillInput('')
  }
  const removeSkill = (s: string) =>
    setDraft({ ...draft, required_skills: draft.required_skills.filter((x) => x !== s) })

  const suggestions = taxonomy
    .filter((s) => skillInput && s.toLowerCase().includes(skillInput.toLowerCase()))
    .filter((s) => !draft.required_skills.includes(s))
    .slice(0, 6)

  const submit = async () => {
    setSubmitting(true)
    try {
      const { data } = await api.post('/jobs', {
        title: draft.title,
        department: draft.department,
        description: draft.description,
        location: draft.location,
        required_skills: draft.required_skills,
        min_experience: draft.min_experience,
        max_experience: draft.max_experience,
        status: draft.status,
      })
      toast.success({ title: 'Job created', message: `${data.title} is live. ARIA is starting Scout.` })
      onCreated?.(data.id)
      onClose()
    } catch (e: any) {
      toast.error({ title: 'Failed to create job', message: e?.response?.data?.detail || 'Try again' })
    } finally {
      setSubmitting(false)
    }
  }

  const stepIcons = [Briefcase, Target, Rocket]

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-card border border-border rounded-2xl w-full max-w-3xl max-h-[90vh] flex flex-col shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-border">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-purple-600/30 flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-purple-400" />
            </div>
            <div>
              <h2 className="text-text-primary font-semibold">Create New Role</h2>
              <p className="text-text-muted text-xs">Step {step} of 3</p>
            </div>
          </div>
          <button onClick={onClose} className="text-text-muted hover:text-text-primary">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-6 py-3 border-b border-border flex items-center gap-2">
          {[1, 2, 3].map((n) => {
            const Icon = stepIcons[n - 1]
            return (
              <div key={n} className="flex-1 flex items-center gap-2">
                <div
                  className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold transition-all ${
                    step >= n ? 'bg-purple-600 text-white' : 'bg-elevated text-text-muted'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                </div>
                {n < 3 && (
                  <div className={`flex-1 h-0.5 ${step > n ? 'bg-purple-600' : 'bg-border'}`} />
                )}
              </div>
            )
          })}
        </div>

        <div className="flex-1 overflow-y-auto p-6 grid grid-cols-1 md:grid-cols-[1fr_240px] gap-6">
          <div className="space-y-4">
            {step === 1 && (
              <>
                <div>
                  <label className="block text-text-secondary text-sm mb-1">Role title *</label>
                  <input
                    value={draft.title}
                    onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                    placeholder="Senior Backend Engineer"
                    className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-text-secondary text-sm mb-1">Department</label>
                    <input
                      value={draft.department}
                      onChange={(e) => setDraft({ ...draft, department: e.target.value })}
                      placeholder="Engineering"
                      className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-text-secondary text-sm mb-1">Location</label>
                    <input
                      value={draft.location}
                      onChange={(e) => setDraft({ ...draft, location: e.target.value })}
                      placeholder="Remote"
                      className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-text-secondary text-sm mb-1">Description</label>
                  <textarea
                    value={draft.description}
                    onChange={(e) => setDraft({ ...draft, description: e.target.value })}
                    rows={5}
                    placeholder="What will this person do?"
                    className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none resize-none"
                  />
                </div>
              </>
            )}

            {step === 2 && (
              <>
                <div>
                  <label className="block text-text-secondary text-sm mb-1">Required skills</label>
                  <div className="relative">
                    <input
                      value={skillInput}
                      onChange={(e) => setSkillInput(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault()
                          addSkill(skillInput)
                        }
                      }}
                      placeholder="Type a skill and hit Enter"
                      className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                    />
                    {suggestions.length > 0 && (
                      <div className="absolute top-full left-0 right-0 mt-1 bg-card border border-border rounded-lg shadow-lg z-10 max-h-48 overflow-y-auto">
                        {suggestions.map((s) => (
                          <button
                            key={s}
                            onClick={() => addSkill(s)}
                            className="block w-full text-left px-3 py-2 text-sm text-text-secondary hover:bg-elevated hover:text-text-primary"
                          >
                            {s}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {draft.required_skills.map((s) => (
                      <span
                        key={s}
                        className="inline-flex items-center gap-1 px-2 py-1 bg-purple-600/20 text-purple-300 text-xs rounded border border-purple-600/30"
                      >
                        {s}
                        <button onClick={() => removeSkill(s)} className="hover:text-white">
                          <X className="w-3 h-3" />
                        </button>
                      </span>
                    ))}
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-text-secondary text-sm mb-1">Min experience (yrs)</label>
                    <input
                      type="number"
                      value={draft.min_experience}
                      onChange={(e) => setDraft({ ...draft, min_experience: +e.target.value })}
                      className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                    />
                  </div>
                  <div>
                    <label className="block text-text-secondary text-sm mb-1">Max experience (yrs)</label>
                    <input
                      type="number"
                      value={draft.max_experience}
                      onChange={(e) => setDraft({ ...draft, max_experience: +e.target.value })}
                      className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm focus:border-purple-500 outline-none"
                    />
                  </div>
                </div>
              </>
            )}

            {step === 3 && (
              <>
                <div className="bg-elevated border border-border rounded-lg p-4">
                  <p className="text-text-primary font-semibold mb-1">{draft.title}</p>
                  <p className="text-text-muted text-xs">{draft.department} · {draft.location}</p>
                  <p className="text-text-secondary text-xs mt-2">
                    {draft.required_skills.length} skills · {draft.min_experience}-{draft.max_experience} yrs
                  </p>
                </div>
                <label className="flex items-center gap-3 p-3 bg-elevated border border-border rounded-lg cursor-pointer">
                  <input
                    type="checkbox"
                    checked={draft.auto_run_scout}
                    onChange={(e) => setDraft({ ...draft, auto_run_scout: e.target.checked })}
                    className="w-4 h-4 accent-purple-600"
                  />
                  <div>
                    <p className="text-text-primary text-sm font-medium">Auto-launch Scout</p>
                    <p className="text-text-muted text-xs">Start sourcing candidates immediately</p>
                  </div>
                </label>
                <label className="flex items-center gap-3 p-3 bg-elevated border border-border rounded-lg cursor-pointer">
                  <input
                    type="checkbox"
                    checked={draft.auto_run_evaluator}
                    onChange={(e) => setDraft({ ...draft, auto_run_evaluator: e.target.checked })}
                    className="w-4 h-4 accent-purple-600"
                  />
                  <div>
                    <p className="text-text-primary text-sm font-medium">Auto-launch Evaluator</p>
                    <p className="text-text-muted text-xs">Score candidates as Scout finds them</p>
                  </div>
                </label>
              </>
            )}
          </div>

          {/* Preview sidebar (visible on step 2 & 3) */}
          <div className="bg-elevated rounded-lg p-4 border border-border h-fit sticky top-0">
            <div className="flex items-center gap-2 mb-3">
              <Sparkles className="w-4 h-4 text-purple-400" />
              <p className="text-text-primary text-sm font-semibold">ARIA preview</p>
            </div>
            {preview ? (
              <>
                <p className="text-3xl font-bold text-purple-400">{preview.estimated_matches}</p>
                <p className="text-text-muted text-xs mt-1">candidates likely match</p>
              </>
            ) : (
              <p className="text-text-muted text-xs">Add skills to see match estimates.</p>
            )}
            <div className="mt-4 space-y-1.5">
              {draft.required_skills.slice(0, 5).map((s) => (
                <div key={s} className="text-[10px] text-text-muted">· {s}</div>
              ))}
            </div>
          </div>
        </div>

        <div className="px-6 py-4 border-t border-border flex items-center justify-between">
          {step > 1 ? (
            <button
              onClick={() => setStep(step - 1)}
              className="flex items-center gap-1 px-4 py-2 text-text-secondary hover:text-text-primary text-sm"
            >
              <ChevronLeft className="w-4 h-4" />
              Back
            </button>
          ) : <div />}

          {step < 3 ? (
            <button
              onClick={() => setStep(step + 1)}
              disabled={step === 1 && !draft.title}
              className="flex items-center gap-1 px-5 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg text-sm font-medium"
            >
              Next
              <ChevronRight className="w-4 h-4" />
            </button>
          ) : (
            <button
              onClick={submit}
              disabled={submitting}
              className="flex items-center gap-2 px-5 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg text-sm font-medium"
            >
              <Rocket className="w-4 h-4" />
              {submitting ? 'Launching...' : 'Launch role'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
