'use client';

import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Search, X, Users, Briefcase, Mail, Loader2 } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';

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

export function GlobalSearch() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<SearchResult | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const debouncedQuery = useDebounce(query, 300);

  // Cmd+K to open
  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setOpen(true);
        setTimeout(() => inputRef.current?.focus(), 50);
      }
      if (e.key === 'Escape') {
        setOpen(false);
        setQuery('');
        setResults(null);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, []);

  // Click outside to close
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    if (open) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [open]);

  // Fetch results
  useEffect(() => {
    if (!debouncedQuery.trim() || debouncedQuery.length < 2) {
      setResults(null);
      return;
    }
    const fetchResults = async () => {
      setLoading(true);
      try {
        const data = await api.get<SearchResult>(`/search?q=${encodeURIComponent(debouncedQuery)}`);
        setResults(data);
      } catch {
        setResults(null);
      } finally {
        setLoading(false);
      }
    };
    fetchResults();
  }, [debouncedQuery]);

  const hasResults = results && (
    results.candidates.length > 0 ||
    results.jobs.length > 0 ||
    results.messages.length > 0
  );

  const navigate = useCallback((path: string) => {
    router.push(path);
    setOpen(false);
    setQuery('');
    setResults(null);
  }, [router]);

  return (
    <>
      {/* Trigger Button */}
      <button
        onClick={() => { setOpen(true); setTimeout(() => inputRef.current?.focus(), 50); }}
        className="flex items-center gap-2 px-3 py-2 text-sm text-gray-400 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors min-w-[200px]"
        aria-label="Open global search (Cmd+K)"
      >
        <Search className="w-4 h-4" />
        <span className="flex-1 text-left">Search...</span>
        <kbd className="text-xs bg-white border border-gray-200 rounded px-1.5 py-0.5 font-mono">⌘K</kbd>
      </button>

      {/* Modal */}
      {open && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 px-4">
          <div className="absolute inset-0 bg-black/30 backdrop-blur-sm" onClick={() => setOpen(false)} />
          <div ref={containerRef} className="relative w-full max-w-xl bg-white rounded-2xl shadow-2xl overflow-hidden z-10">
            {/* Input */}
            <div className="flex items-center gap-3 p-4 border-b border-gray-100">
              <Search className="w-5 h-5 text-gray-400 flex-shrink-0" />
              <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search candidates, jobs, messages..."
                className="flex-1 text-sm outline-none placeholder:text-gray-400"
                autoFocus
              />
              {loading && <Loader2 className="w-4 h-4 text-purple-500 animate-spin" />}
              {query && (
                <button onClick={() => { setQuery(''); setResults(null); }} className="text-gray-400 hover:text-gray-600">
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>

            {/* Results */}
            {query.length >= 2 && (
              <div className="max-h-[400px] overflow-y-auto">
                {loading && !results && (
                  <div className="space-y-2 p-4">
                    {[1, 2, 3].map((i) => (
                      <div key={i} className="flex items-center gap-3">
                        <div className="h-8 w-8 rounded-full bg-gray-200 animate-pulse" />
                        <div className="flex-1">
                          <div className="h-3 w-32 bg-gray-200 rounded animate-pulse mb-1" />
                          <div className="h-3 w-24 bg-gray-100 rounded animate-pulse" />
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {!loading && !hasResults && (
                  <div className="p-8 text-center text-sm text-gray-500">
                    No results for &ldquo;{query}&rdquo;
                  </div>
                )}

                {hasResults && (
                  <div className="p-2">
                    {results.candidates.length > 0 && (
                      <div className="mb-1">
                        <div className="px-3 py-1.5 text-xs font-semibold text-gray-400 uppercase tracking-wider flex items-center gap-2">
                          <Users className="w-3.5 h-3.5" /> Candidates
                        </div>
                        {results.candidates.map((c) => (
                          <button
                            key={c.id}
                            onClick={() => navigate(`/candidates/${c.id}`)}
                            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-purple-50 text-left transition-colors"
                          >
                            <div className="w-8 h-8 rounded-full bg-purple-100 flex items-center justify-center text-purple-600 font-bold text-sm flex-shrink-0">
                              {c.name[0]}
                            </div>
                            <div>
                              <div className="text-sm font-medium text-gray-900">{c.name}</div>
                              <div className="text-xs text-gray-500">{c.role}{c.company ? ` · ${c.company}` : ''}</div>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}

                    {results.jobs.length > 0 && (
                      <div className="mb-1">
                        <div className="px-3 py-1.5 text-xs font-semibold text-gray-400 uppercase tracking-wider flex items-center gap-2">
                          <Briefcase className="w-3.5 h-3.5" /> Jobs
                        </div>
                        {results.jobs.map((j) => (
                          <button
                            key={j.id}
                            onClick={() => navigate(`/jobs/${j.id}`)}
                            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-purple-50 text-left transition-colors"
                          >
                            <div className="w-8 h-8 rounded-lg bg-blue-50 flex items-center justify-center flex-shrink-0">
                              <Briefcase className="w-4 h-4 text-blue-500" />
                            </div>
                            <div>
                              <div className="text-sm font-medium text-gray-900">{j.title}</div>
                              <div className="text-xs text-gray-500">{j.department}{j.status ? ` · ${j.status}` : ''}</div>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}

                    {results.messages.length > 0 && (
                      <div>
                        <div className="px-3 py-1.5 text-xs font-semibold text-gray-400 uppercase tracking-wider flex items-center gap-2">
                          <Mail className="w-3.5 h-3.5" /> Messages
                        </div>
                        {results.messages.map((m) => (
                          <button
                            key={m.id}
                            onClick={() => navigate(`/outreach`)}
                            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg hover:bg-purple-50 text-left transition-colors"
                          >
                            <div className="w-8 h-8 rounded-lg bg-green-50 flex items-center justify-center flex-shrink-0">
                              <Mail className="w-4 h-4 text-green-500" />
                            </div>
                            <div>
                              <div className="text-sm font-medium text-gray-900">{m.subject || 'Outreach message'}</div>
                              <div className="text-xs text-gray-500 capitalize">{m.status}</div>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {!query && (
              <div className="p-6 text-center text-sm text-gray-400">
                Type to search across candidates, jobs, and messages
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

export default GlobalSearch;
