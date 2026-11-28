'use client';

import React, { useState } from 'react';
import { AlertTriangle, Info, Loader2, X } from 'lucide-react';

type ModalVariant = 'danger' | 'warning' | 'info';

interface ConfirmModalProps {
  isOpen: boolean;
  title: string;
  message: string;
  variant?: ModalVariant;
  confirmLabel?: string;
  cancelLabel?: string;
  onConfirm: () => Promise<void> | void;
  onCancel: () => void;
}

const VARIANT_CONFIG: Record<ModalVariant, {
  iconBg: string;
  iconColor: string;
  icon: React.ReactNode;
  confirmBg: string;
}> = {
  danger: {
    iconBg: 'bg-critical/10',
    iconColor: 'text-critical',
    icon: <AlertTriangle className="w-6 h-6" />,
    confirmBg: 'bg-critical hover:bg-critical',
  },
  warning: {
    iconBg: 'bg-warning/10',
    iconColor: 'text-warning',
    icon: <AlertTriangle className="w-6 h-6" />,
    confirmBg: 'bg-warning hover:bg-warning',
  },
  info: {
    iconBg: 'bg-brand/10',
    iconColor: 'text-brand-soft',
    icon: <Info className="w-6 h-6" />,
    confirmBg: 'bg-brand hover:bg-brand-strong',
  },
};

export function ConfirmModal({
  isOpen,
  title,
  message,
  variant = 'info',
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  onConfirm,
  onCancel,
}: ConfirmModalProps) {
  const [loading, setLoading] = useState(false);
  const config = VARIANT_CONFIG[variant];

  if (!isOpen) return null;

  const handleConfirm = async () => {
    setLoading(true);
    try {
      await onConfirm();
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Overlay */}
      <div
        className="absolute inset-0 bg-black/40 backdrop-blur-sm"
        onClick={onCancel}
      />

      {/* Card */}
      <div className="relative bg-card rounded-2xl shadow-2xl max-w-md w-full p-6 z-10 animate-in zoom-in-95 duration-200">
        <button
          onClick={onCancel}
          className="absolute top-4 right-4 text-text-muted hover:text-text-secondary transition-colors"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex flex-col items-center text-center">
          <div className={`flex items-center justify-center w-14 h-14 rounded-full ${config.iconBg} ${config.iconColor} mb-4`}>
            {config.icon}
          </div>

          <h3 className="text-lg font-bold text-text-primary mb-2">{title}</h3>
          <p className="text-sm text-text-secondary mb-6 leading-relaxed">{message}</p>

          <div className="flex gap-3 w-full">
            <button
              onClick={onCancel}
              disabled={loading}
              className="flex-1 px-4 py-2.5 text-sm font-medium text-text-secondary bg-elevated rounded-lg hover:bg-border transition-colors disabled:opacity-50"
            >
              {cancelLabel}
            </button>
            <button
              onClick={handleConfirm}
              disabled={loading}
              className={`flex-1 px-4 py-2.5 text-sm font-medium text-white rounded-lg transition-colors disabled:opacity-50 flex items-center justify-center gap-2 ${config.confirmBg}`}
            >
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {confirmLabel}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default ConfirmModal;
