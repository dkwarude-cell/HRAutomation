'use client';

import React from 'react';
import { Users, Mail, TrendingUp, Search, Activity, LucideIcon } from 'lucide-react';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  actionLabel,
  onAction,
  className = '',
}: EmptyStateProps) {
  return (
    <div className={`flex flex-col items-center justify-center py-16 px-8 text-center ${className}`}>
      {Icon && (
        <div className="flex items-center justify-center w-16 h-16 rounded-full bg-brand/10 mb-5">
          <Icon className="w-8 h-8 text-brand-soft" />
        </div>
      )}
      <h3 className="text-lg font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-sm text-text-secondary max-w-sm leading-relaxed mb-6">{description}</p>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="px-5 py-2.5 bg-brand text-white text-sm font-medium rounded-lg hover:bg-brand-strong transition-colors"
          data-testid="empty-state-action"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}

export function EmptyShortlist({ onAction }: { onAction?: () => void }) {
  return (
    <EmptyState
      icon={Users}
      title="No candidates shortlisted yet"
      description="ARIA is scanning candidates and will surface top matches once the evaluation pipeline runs."
      actionLabel="Run Evaluator Now"
      onAction={onAction}
    />
  );
}

export function EmptyCampaign({ onAction }: { onAction?: () => void }) {
  return (
    <EmptyState
      icon={Mail}
      title="No outreach messages yet"
      description="Approve candidates from the shortlist to trigger personalized outreach drafts from ARIA."
      actionLabel="View Shortlist"
      onAction={onAction}
    />
  );
}

export function EmptyPredictions({ onAction }: { onAction?: () => void }) {
  return (
    <EmptyState
      icon={TrendingUp}
      title="No hiring predictions yet"
      description="ARIA's Predictor agent needs at least one job role to start forecasting future hiring needs."
      actionLabel="Create First Job Role"
      onAction={onAction}
    />
  );
}

export function EmptySearch({ query }: { query?: string }) {
  return (
    <EmptyState
      icon={Search}
      title={query ? `No results for "${query}"` : 'Start searching'}
      description={
        query
          ? 'Try different keywords, check spelling, or search by skills or company name.'
          : 'Search across candidates, job roles, and outreach messages.'
      }
    />
  );
}

export function EmptyAgentLogs({ onAction }: { onAction?: () => void }) {
  return (
    <EmptyState
      icon={Activity}
      title="No agent activity yet"
      description="Agent logs will appear here once ARIA starts running. Create a job role to kick off the pipeline."
      actionLabel="Create Job Role"
      onAction={onAction}
    />
  );
}

export default EmptyState;
