'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Briefcase, Loader2, Mail, Search, Users, X } from 'lucide-react';
import { useRouter } from 'next/navigation';
import api from '@/lib/api';
import { useAppStore } from '@/store/useAppStore';
import { Avatar } from '@/components/ui/kit';

interface SearchResult {
  candidates: Array<{ id: string; name: string; role?: string; company?: string }>;
  jobs: Array<{ id: string; title: string; department?: string; status?: string }>;
  messages: Array<{ id: string; subject?: string; status?: string; candidate_id?: string }>;
  query: string;
}

function useDebounce<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState<T>(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return debounced;
}

function Group({ icon, label, children }: { icon: React.ReactNode; label: string; children: React.ReactNode }) {
  return (
    <div className="mb-1">
      <div className="label-caps flex items-center gap-2 px-3 py-1.5">{icon}{label}</div>
      {children}
    </div>
  );
}

const rowClass = 'flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition-colors hover:bg-elevated';

export function GlobalSearch() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SearchResult | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const router = useRouter();
  const { setCurrentJobRole } = useAppStore();
  const debouncedQuery = useDebounce(query, 250);

  const close = useCallback(() => { setOpen(false); setQuery(''); setResults(null); }, []);
  const openSearch = () => { setOpen(true); setTimeout(() => inputRef.current?.focus(), 30); };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openSearch(); }
      if (e.key === 'Escape') close();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [close]);

  useEffect(() => {
    if (debouncedQuery.trim().length < 2) { setResults(null); return; }
    let cancelled = false;
    setLoading(true);
    api.get<SearchResult>('/search', { params: { q: debouncedQuery } })
      .then((res) => { if (!cancelled) setResults(res.data); })
      .catch(() => { if (!cancelled) setResults(null); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [debouncedQuery]);

  const go = (path: string) => { router.push(path); close(); };
  const has = results && (results.candidates.length || results.jobs.length || results.messages.length);

  return (
    <>
      <button onClick={openSearch} aria-label="Search (Ctrl+K)"
        className="flex w-full max-w-sm items-center gap-2 rounded-lg border border-border bg-elevated px-3 py-2 text-[13px] text-text-muted transition-colors hover:border-border-strong">
        <Search className="h-4 w-4" />
        <span className="flex-1 truncate whitespace-nowrap text-left">Search candidates, roles, messages…</span>
        <kbd className="hidden flex-shrink-0 rounded border border-border bg-card px-1.5 py-0.5 font-mono text-[10px] lg:inline">Ctrl K</kbd>
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-24">
          <div className="absolute inset-0 bg-black/40 backdrop-blur-sm" onClick={close} />
          <div className="animate-fade-in relative z-10 w-full max-w-xl overflow-hidden rounded-2xl border border-border bg-card shadow-elevated">
            <div className="flex items-center gap-3 border-b border-border p-4">
              <Search className="h-5 w-5 flex-shrink-0 text-text-muted" />
              <input ref={inputRef} value={query} onChange={(e) => setQuery(e.target.value)} autoFocus
                placeholder="Search candidates, roles, messages…"
                className="flex-1 bg-transparent text-sm text-text-primary outline-none placeholder:text-text-muted" />
              {loading && <Loader2 className="h-4 w-4 animate-spin text-brand-soft" />}
              {query && <button onClick={() => { setQuery(''); setResults(null); }} className="text-text-muted hover:text-text-primary"><X className="h-4 w-4" /></button>}
            </div>

            <div className="max-h-[420px] overflow-y-auto">
              {query.trim().length < 2 && <p className="p-6 text-center text-[13px] text-text-muted">Type at least 2 characters to search your candidates, roles and messages.</p>}
              {query.trim().length >= 2 && !loading && !has && <p className="p-8 text-center text-[13px] text-text-secondary">No results for &ldquo;{query}&rdquo;</p>}
              {has ? (
                <div className="p-2">
                  {results!.candidates.length > 0 && (
                    <Group icon={<Users className="h-3.5 w-3.5" />} label="Candidates">
                      {results!.candidates.map((c) => (
                        <button key={c.id} onClick={() => go(`/candidates/${c.id}`)} className={rowClass}>
                          <Avatar name={c.name} size={32} />
                          <div className="min-w-0">
                            <div className="truncate text-sm font-medium text-text-primary">{c.name}</div>
                            <div className="truncate text-xs text-text-muted">{[c.role, c.company].filter(Boolean).join(' · ')}</div>
                          </div>
                        </button>
                      ))}
                    </Group>
                  )}
                  {results!.jobs.length > 0 && (
                    <Group icon={<Briefcase className="h-3.5 w-3.5" />} label="Roles">
                      {results!.jobs.map((j) => (
                        <button key={j.id} className={rowClass}
                          onClick={() => { setCurrentJobRole({ id: j.id, title: j.title, department: j.department, status: j.status || 'active' }); go('/dashboard'); }}>
                          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-info/10 text-info"><Briefcase className="h-4 w-4" /></div>
                          <div className="min-w-0">
                            <div className="truncate text-sm font-medium text-text-primary">{j.title}</div>
                            <div className="truncate text-xs text-text-muted">{[j.department, j.status].filter(Boolean).join(' · ')}</div>
                          </div>
                        </button>
                      ))}
                    </Group>
                  )}
                  {results!.messages.length > 0 && (
                    <Group icon={<Mail className="h-3.5 w-3.5" />} label="Messages">
                      {results!.messages.map((m) => (
                        <button key={m.id} onClick={() => go('/outreach')} className={rowClass}>
                          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-success/10 text-success"><Mail className="h-4 w-4" /></div>
                          <div className="min-w-0">
                            <div className="truncate text-sm font-medium text-text-primary">{m.subject || 'Outreach message'}</div>
                            <div className="text-xs capitalize text-text-muted">{m.status?.replace('_', ' ')}</div>
                          </div>
                        </button>
                      ))}
                    </Group>
                  )}
                </div>
              ) : null}
            </div>
          </div>
        </div>
      )}
    </>
  );
}

export default GlobalSearch;
