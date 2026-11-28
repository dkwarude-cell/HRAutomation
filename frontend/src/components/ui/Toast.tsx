'use client';

import React, { useEffect } from 'react';
import { AlertTriangle, CheckCircle, Info, X, XCircle } from 'lucide-react';
import { useToastStore, Toast, ToastType } from '@/store/useToastStore';

const ICONS: Record<ToastType, React.ReactNode> = {
  success: <CheckCircle className="h-5 w-5 text-success" />,
  error: <XCircle className="h-5 w-5 text-critical" />,
  info: <Info className="h-5 w-5 text-brand-soft" />,
  warning: <AlertTriangle className="h-5 w-5 text-warning" />,
};

const EDGE: Record<ToastType, string> = {
  success: 'border-l-success',
  error: 'border-l-critical',
  info: 'border-l-brand',
  warning: 'border-l-warning',
};

const DEFAULT_DURATION = 4500;

function ToastItem({ toast }: { toast: Toast }) {
  const { removeToast } = useToastStore();
  const duration = toast.duration ?? DEFAULT_DURATION;

  useEffect(() => {
    const timer = setTimeout(() => removeToast(toast.id), duration);
    return () => clearTimeout(timer);
  }, [toast.id, duration, removeToast]);

  return (
    <div data-testid="toast" role="alert"
      className={`animate-fade-in flex min-w-[300px] max-w-[420px] items-start gap-3 rounded-xl border border-l-4 border-border bg-card p-4 shadow-elevated ${EDGE[toast.type]}`}>
      <div className="mt-0.5 flex-shrink-0">{ICONS[toast.type]}</div>
      <div className="min-w-0 flex-1">
        <p className="text-sm font-semibold text-text-primary">{toast.title}</p>
        {toast.message && <p className="mt-0.5 text-[13px] text-text-secondary">{toast.message}</p>}
      </div>
      <button onClick={() => removeToast(toast.id)} aria-label="Dismiss"
        className="flex-shrink-0 text-text-muted transition-colors hover:text-text-primary">
        <X className="h-4 w-4" />
      </button>
    </div>
  );
}

export function Toaster() {
  const { toasts } = useToastStore();
  if (toasts.length === 0) return null;
  return (
    <div className="pointer-events-none fixed bottom-6 right-6 z-[60] flex flex-col gap-3" aria-live="polite">
      {toasts.map((toast) => (
        <div key={toast.id} className="pointer-events-auto"><ToastItem toast={toast} /></div>
      ))}
    </div>
  );
}

export default Toaster;
