'use client'
import { useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { AlertCircle, CheckCircle2, Download, FileText, FileUp, Sparkles, UploadCloud, XCircle } from 'lucide-react'
import api from '@/lib/api'
import { cn } from '@/lib/utils'
import { useToast } from '@/hooks/useToast'
import { useAppStore } from '@/store/useAppStore'
import { apiError, Badge, Button, Field, Input, Modal, Tabs, Textarea } from '@/components/ui/kit'

type Mode = 'cv' | 'csv' | 'manual'

interface UploadResult { file: string; status: 'created' | 'duplicate' | 'error'; full_name?: string; message?: string }
interface ImportResult { created: number; skipped: { row: number; reason: string }[] }

const CSV_TEMPLATE = 'full_name,email,current_role,current_company,years_experience,skills,location,assessment_score\n' +
  'Jane Doe,jane@example.com,Data Engineer,Acme,5,Python;SQL;Airflow,Pune,\n'

export default function AddCandidatesModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  const qc = useQueryClient()
  const toast = useToast()
  const role = useAppStore((s) => s.currentJobRole)
  const [mode, setMode] = useState<Mode>('cv')
  const [busy, setBusy] = useState(false)
  const [added, setAdded] = useState(0)
  const [dragging, setDragging] = useState(false)
  const [cvResults, setCvResults] = useState<UploadResult[] | null>(null)
  const [csvResult, setCsvResult] = useState<ImportResult | null>(null)
  const [form, setForm] = useState({ full_name: '', email: '', current_role: '', current_company: '', years_experience: '', skills: '', location: '', bio: '' })
  const [formError, setFormError] = useState<string | null>(null)
  const cvInput = useRef<HTMLInputElement>(null)
  const csvInput = useRef<HTMLInputElement>(null)

  const refresh = (n: number) => {
    if (n > 0) {
      setAdded((a) => a + n)
      qc.invalidateQueries({ queryKey: ['candidates'] })
      qc.invalidateQueries({ queryKey: ['dashboard'] })
      qc.invalidateQueries({ queryKey: ['candidate-skills'] })
    }
  }

  const uploadCVs = async (files: FileList | File[]) => {
    const list = Array.from(files)
    if (!list.length) return
    const body = new FormData()
    list.forEach((f) => body.append('files', f))
    setBusy(true)
    setCvResults(null)
    try {
      const { data } = await api.post<UploadResult[]>('/candidates/upload', body)
      setCvResults(data)
      refresh(data.filter((r) => r.status === 'created').length)
    } catch (err) {
      toast.error({ title: 'Upload failed', message: apiError(err) })
    } finally {
      setBusy(false)
    }
  }

  const importCSV = async (file?: File) => {
    if (!file) return
    const body = new FormData()
    body.append('file', file)
    setBusy(true)
    setCsvResult(null)
    try {
      const { data } = await api.post<ImportResult>('/candidates/import', body)
      setCsvResult(data)
      refresh(data.created)
    } catch (err) {
      toast.error({ title: 'Import failed', message: apiError(err) })
    } finally {
      setBusy(false)
      if (csvInput.current) csvInput.current.value = ''
    }
  }

  const addOne = async (e: React.FormEvent) => {
    e.preventDefault()
    setFormError(null)
    setBusy(true)
    try {
      await api.post('/candidates', {
        full_name: form.full_name.trim(),
        email: form.email.trim() || null,
        current_role: form.current_role.trim() || null,
        current_company: form.current_company.trim() || null,
        years_experience: Number(form.years_experience) || 0,
        skills: form.skills.split(/[,;]/).map((s) => s.trim()).filter(Boolean),
        location: form.location.trim() || null,
        bio: form.bio.trim() || null,
        source: 'manual',
      })
      toast.success({ title: `${form.full_name} added` })
      setForm({ full_name: '', email: '', current_role: '', current_company: '', years_experience: '', skills: '', location: '', bio: '' })
      refresh(1)
    } catch (err) {
      setFormError(apiError(err, 'Could not add the candidate'))
    } finally {
      setBusy(false)
    }
  }

  const matchNow = async () => {
    if (!role) return
    try {
      await api.post(`/jobs/${role.id}/match`)
      toast.success({ title: 'Scoring started', message: `ARIA is matching your candidates against ${role.title}. Results appear in a minute.` })
      setTimeout(() => qc.invalidateQueries({ queryKey: ['dashboard'] }), 8000)
      setTimeout(() => qc.invalidateQueries({ queryKey: ['shortlist-map'] }), 8000)
      close()
    } catch (err) {
      toast.error({ title: 'Could not start scoring', message: apiError(err) })
    }
  }

  const close = () => {
    setCvResults(null); setCsvResult(null); setAdded(0); setFormError(null)
    onClose()
  }

  const downloadTemplate = () => {
    const url = URL.createObjectURL(new Blob([CSV_TEMPLATE], { type: 'text/csv' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: 'aria-candidates-template.csv' })
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <Modal open={open} onClose={close} width={640} title="Add candidates"
      subtitle="Candidates are private to your account. ARIA reads CVs and extracts skills and experience."
      footer={added > 0 ? (
        <>
          <span className="mr-auto self-center text-[13px] text-text-secondary">
            <span className="font-semibold text-success">{added} added</span>{role ? '. Score them now?' : '. Create a role to score them.'}
          </span>
          <Button variant="ghost" onClick={close}>Done</Button>
          {role && <Button onClick={matchNow} icon={<Sparkles className="h-3.5 w-3.5" />}>Match against {role.title}</Button>}
        </>
      ) : <Button variant="ghost" onClick={close}>Close</Button>}>
      <div className="mb-5">
        <Tabs value={mode} onChange={setMode} tabs={[
          { value: 'cv', label: 'Upload CVs' }, { value: 'csv', label: 'Import CSV' }, { value: 'manual', label: 'Add one' },
        ]} />
      </div>

      {mode === 'cv' && (
        <div>
          <div onDragOver={(e) => { e.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)}
            onDrop={(e) => { e.preventDefault(); setDragging(false); uploadCVs(e.dataTransfer.files) }}
            onClick={() => cvInput.current?.click()}
            className={cn('flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors',
              dragging ? 'border-brand bg-brand/10' : 'border-border hover:border-brand/50 hover:bg-elevated')}>
            <UploadCloud className="mb-3 h-8 w-8 text-brand-soft" />
            <p className="text-sm font-semibold text-text-primary">{busy ? 'Reading CVs…' : 'Drop CV files here or click to choose'}</p>
            <p className="mt-1 text-xs text-text-muted">PDF, Word (.docx), TXT or Markdown · up to 50 files · 5 MB each</p>
            <input ref={cvInput} type="file" multiple hidden accept=".pdf,.docx,.txt,.md"
              onChange={(e) => e.target.files && uploadCVs(e.target.files)} />
          </div>
          {cvResults && (
            <ul className="mt-4 divide-y divide-border rounded-xl border border-border">
              {cvResults.map((r, i) => (
                <li key={i} className="flex items-start gap-3 px-4 py-2.5">
                  {r.status === 'created' ? <CheckCircle2 className="mt-0.5 h-4 w-4 flex-shrink-0 text-success" />
                    : r.status === 'duplicate' ? <AlertCircle className="mt-0.5 h-4 w-4 flex-shrink-0 text-warning" />
                      : <XCircle className="mt-0.5 h-4 w-4 flex-shrink-0 text-critical" />}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[13px] font-medium text-text-primary">{r.full_name || r.file}</p>
                    <p className="truncate text-xs text-text-muted">{r.file}{r.message ? ` · ${r.message}` : ''}</p>
                  </div>
                  <Badge tone={r.status === 'created' ? 'success' : r.status === 'duplicate' ? 'warning' : 'critical'}>{r.status}</Badge>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {mode === 'csv' && (
        <div className="space-y-4">
          <div className="flex items-start gap-3 rounded-xl border border-border bg-elevated p-4">
            <FileText className="mt-0.5 h-5 w-5 flex-shrink-0 text-brand-soft" />
            <div className="flex-1 text-[13px] leading-relaxed text-text-secondary">
              One candidate per row with a header row. Only a <span className="font-semibold text-text-primary">name</span> column is
              required; skills can be separated with semicolons. Duplicate emails are skipped.
            </div>
            <Button size="sm" variant="ghost" onClick={downloadTemplate} icon={<Download className="h-3.5 w-3.5" />}>Template</Button>
          </div>
          <Button onClick={() => csvInput.current?.click()} loading={busy} icon={<FileUp className="h-3.5 w-3.5" />}>Choose CSV file</Button>
          <input ref={csvInput} type="file" hidden accept=".csv,text/csv" onChange={(e) => importCSV(e.target.files?.[0])} />
          {csvResult && (
            <div className="rounded-xl border border-border p-4">
              <p className="text-[13px] font-semibold text-text-primary">
                <span className="text-success">{csvResult.created} imported</span>
                {csvResult.skipped.length > 0 && <span className="text-text-secondary"> · {csvResult.skipped.length} skipped</span>}
              </p>
              {csvResult.skipped.length > 0 && (
                <ul className="mt-2 max-h-40 space-y-1 overflow-y-auto text-xs text-text-secondary">
                  {csvResult.skipped.map((s) => <li key={s.row}>Row {s.row}: {s.reason}</li>)}
                </ul>
              )}
            </div>
          )}
        </div>
      )}

      {mode === 'manual' && (
        <form onSubmit={addOne} className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2"><Field label="Full name *"><Input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></Field></div>
          <Field label="Email"><Input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
          <Field label="Location"><Input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></Field>
          <Field label="Current role"><Input value={form.current_role} onChange={(e) => setForm({ ...form, current_role: e.target.value })} /></Field>
          <Field label="Current company"><Input value={form.current_company} onChange={(e) => setForm({ ...form, current_company: e.target.value })} /></Field>
          <Field label="Years of experience"><Input type="number" min={0} step={0.5} value={form.years_experience} onChange={(e) => setForm({ ...form, years_experience: e.target.value })} /></Field>
          <Field label="Skills" hint="Comma-separated"><Input value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} placeholder="Python, SQL, AWS" /></Field>
          <div className="sm:col-span-2"><Field label="Summary"><Textarea value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} placeholder="Short summary of their experience" /></Field></div>
          {formError && <p className="text-[13px] text-critical sm:col-span-2">{formError}</p>}
          <div className="sm:col-span-2"><Button type="submit" loading={busy}>Add candidate</Button></div>
        </form>
      )}
    </Modal>
  )
}
