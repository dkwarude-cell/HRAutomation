'use client'
import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { Sparkles, Building2, Briefcase, Rocket, ChevronRight, Search, Brain, Mail, TrendingUp } from 'lucide-react'
import api from '@/lib/api'
import { useToast } from '@/hooks/useToast'

export default function OnboardingPage() {
  const router = useRouter()
  const toast = useToast()
  const [step, setStep] = useState(1)
  const [company, setCompany] = useState({ name: '', size: '11-50', industry: 'Technology' })
  const [job, setJob] = useState({ title: '', description: '', skills: [] as string[] })
  const [extracting, setExtracting] = useState(false)
  const [launching, setLaunching] = useState(false)

  const extractSkills = async () => {
    setExtracting(true)
    try {
      const { data } = await api.post('/jobs/extract-skills', { job_description: job.description })
      setJob({ ...job, skills: data.skills })
      toast.success(`Extracted ${data.skills.length} skills`)
    } catch (e: any) {
      toast.error('Failed to extract skills')
    } finally {
      setExtracting(false)
    }
  }

  const launch = async () => {
    setLaunching(true)
    try {
      await api.post('/jobs', {
        title: job.title,
        description: job.description,
        required_skills: job.skills,
        min_experience: 2,
        max_experience: 10,
        status: 'active',
      })
      setTimeout(() => {
        router.push('/dashboard')
      }, 2500)
    } catch (e: any) {
      toast.error('Launch failed')
      setLaunching(false)
    }
  }

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center p-6">
      <div className="w-full max-w-2xl">
        {/* Progress dots */}
        <div className="flex justify-center gap-2 mb-8">
          {[1, 2, 3, 4].map((n) => (
            <div
              key={n}
              className={`h-2 rounded-full transition-all ${step >= n ? 'w-12 bg-purple-500' : 'w-2 bg-elevated'}`}
            />
          ))}
        </div>

        <div className="bg-card border border-border rounded-2xl p-8 shadow-2xl">
          {/* Step 1: Welcome */}
          {step === 1 && (
            <div className="text-center space-y-5">
              <div className="w-16 h-16 mx-auto rounded-2xl bg-purple-600/30 flex items-center justify-center">
                <Sparkles className="w-8 h-8 text-purple-400" />
              </div>
              <h1 className="text-text-primary text-3xl font-bold">Welcome to ARIA</h1>
              <p className="text-text-secondary">
                Your autonomous recruitment intelligence. We'll get you hiring smarter in under 3 minutes.
              </p>
              <button
                onClick={() => setStep(2)}
                className="px-6 py-3 bg-purple-600 hover:bg-purple-500 text-white rounded-lg font-medium inline-flex items-center gap-2"
              >
                Get started <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* Step 2: Company */}
          {step === 2 && (
            <div className="space-y-5">
              <div className="flex items-center gap-3">
                <Building2 className="w-6 h-6 text-purple-400" />
                <h2 className="text-text-primary text-xl font-semibold">Tell us about your company</h2>
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Company name</label>
                <input
                  value={company.name}
                  onChange={(e) => setCompany({ ...company, name: e.target.value })}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary"
                  placeholder="Acme Corp"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-text-secondary text-sm mb-1">Team size</label>
                  <select
                    value={company.size}
                    onChange={(e) => setCompany({ ...company, size: e.target.value })}
                    className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary"
                  >
                    <option>1-10</option>
                    <option>11-50</option>
                    <option>51-200</option>
                    <option>201-1000</option>
                    <option>1000+</option>
                  </select>
                </div>
                <div>
                  <label className="block text-text-secondary text-sm mb-1">Industry</label>
                  <select
                    value={company.industry}
                    onChange={(e) => setCompany({ ...company, industry: e.target.value })}
                    className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary"
                  >
                    <option>Technology</option>
                    <option>Finance</option>
                    <option>Healthcare</option>
                    <option>Education</option>
                    <option>Other</option>
                  </select>
                </div>
              </div>
              <button
                onClick={() => setStep(3)}
                disabled={!company.name}
                className="w-full px-6 py-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg font-medium"
              >
                Continue
              </button>
            </div>
          )}

          {/* Step 3: First job */}
          {step === 3 && (
            <div className="space-y-5">
              <div className="flex items-center gap-3">
                <Briefcase className="w-6 h-6 text-purple-400" />
                <h2 className="text-text-primary text-xl font-semibold">Post your first role</h2>
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Job title</label>
                <input
                  value={job.title}
                  onChange={(e) => setJob({ ...job, title: e.target.value })}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary"
                  placeholder="Senior Backend Engineer"
                />
              </div>
              <div>
                <label className="block text-text-secondary text-sm mb-1">Paste job description</label>
                <textarea
                  value={job.description}
                  onChange={(e) => setJob({ ...job, description: e.target.value })}
                  rows={6}
                  className="w-full bg-elevated border border-border rounded-lg px-3 py-2 text-text-primary text-sm"
                  placeholder="Paste your full JD here — ARIA will extract the skills."
                />
              </div>
              <button
                onClick={extractSkills}
                disabled={!job.description || extracting}
                className="px-4 py-2 bg-elevated hover:bg-elevated/80 border border-purple-600/40 text-purple-300 rounded-lg text-sm font-medium inline-flex items-center gap-2"
              >
                <Sparkles className="w-4 h-4" />
                {extracting ? 'Extracting...' : 'Extract skills with ARIA'}
              </button>
              {job.skills.length > 0 && (
                <div className="flex flex-wrap gap-1.5 p-3 bg-elevated rounded-lg">
                  {job.skills.map((s) => (
                    <span key={s} className="px-2 py-1 bg-purple-600/20 text-purple-300 text-xs rounded border border-purple-600/30">
                      {s}
                    </span>
                  ))}
                </div>
              )}
              <button
                onClick={() => setStep(4)}
                disabled={!job.title}
                className="w-full px-6 py-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-40 text-white rounded-lg font-medium"
              >
                Continue
              </button>
            </div>
          )}

          {/* Step 4: Launch */}
          {step === 4 && (
            <div className="space-y-5 text-center">
              <div className="w-16 h-16 mx-auto rounded-2xl bg-purple-600/30 flex items-center justify-center">
                <Rocket className="w-8 h-8 text-purple-400" />
              </div>
              <h2 className="text-text-primary text-2xl font-bold">Ready to launch</h2>
              <p className="text-text-secondary text-sm">Your four agents are about to start working in parallel.</p>

              <div className="grid grid-cols-2 gap-3 text-left">
                {[
                  { name: 'Scout', icon: Search, color: 'text-blue-400' },
                  { name: 'Evaluator', icon: Brain, color: 'text-purple-400' },
                  { name: 'Engager', icon: Mail, color: 'text-cyan-400' },
                  { name: 'Predictor', icon: TrendingUp, color: 'text-yellow-400' },
                ].map((a, i) => (
                  <div
                    key={a.name}
                    className={`p-3 bg-elevated border border-border rounded-lg transition-all ${launching ? 'animate-pulse' : ''}`}
                    style={{ animationDelay: `${i * 200}ms` }}
                  >
                    <a.icon className={`w-5 h-5 ${a.color}`} />
                    <p className="text-text-primary text-sm font-semibold mt-2">{a.name}</p>
                    <p className="text-text-muted text-xs">{launching ? 'Starting...' : 'Ready'}</p>
                  </div>
                ))}
              </div>

              <button
                onClick={launch}
                disabled={launching}
                className="w-full px-6 py-3 bg-purple-600 hover:bg-purple-500 disabled:opacity-60 text-white rounded-lg font-medium inline-flex items-center justify-center gap-2"
              >
                <Rocket className="w-4 h-4" />
                {launching ? 'Launching agents...' : 'Launch ARIA'}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
