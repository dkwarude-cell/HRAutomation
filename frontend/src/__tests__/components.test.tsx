import { render, screen } from '@testing-library/react';
import MatchScoreGauge from '@/components/candidates/MatchScoreGauge';
import CandidateCard from '@/components/candidates/CandidateCard';
import { EmptyState } from '@/components/ui/EmptyState';
import { Users } from 'lucide-react';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({ push: jest.fn() }),
}));

describe('MatchScoreGauge', () => {
  it('renders the formatted score', () => {
    render(<MatchScoreGauge score={87} />);
    expect(screen.getByText(/87/)).toBeInTheDocument();
  });

  it('handles a low score', () => {
    render(<MatchScoreGauge score={12} />);
    expect(screen.getByText(/12/)).toBeInTheDocument();
  });
});

describe('CandidateCard', () => {
  it('renders the candidate name and company', () => {
    render(
      <CandidateCard
        id="1"
        full_name="Jane Doe"
        current_role="Backend Engineer"
        current_company="Acme"
        years_experience={5}
        skills={['Python', 'React']}
        assessment_score={88}
        matchScore={92}
      />
    );
    expect(screen.getByText('Jane Doe')).toBeInTheDocument();
    expect(screen.getByText(/Acme/)).toBeInTheDocument();
  });
});

describe('EmptyState', () => {
  it('renders title and description', () => {
    render(<EmptyState icon={Users} title="No candidates" description="Sourcing soon..." />);
    expect(screen.getByText('No candidates')).toBeInTheDocument();
    expect(screen.getByText(/Sourcing soon/)).toBeInTheDocument();
  });

  it('renders an action button when provided', () => {
    const onAction = jest.fn();
    render(
      <EmptyState
        title="Empty"
        description="desc"
        actionLabel="Do thing"
        onAction={onAction}
      />
    );
    const btn = screen.getByRole('button', { name: /Do thing/i });
    expect(btn).toBeInTheDocument();
  });
});

describe('Toast store', () => {
  it('can add and remove toasts', () => {
    const { useToastStore } = require('@/store/useToastStore');
    useToastStore.getState().addToast({ type: 'success', title: 'hello' });
    expect(useToastStore.getState().toasts.length).toBeGreaterThan(0);
    const id = useToastStore.getState().toasts[0].id;
    useToastStore.getState().removeToast(id);
    expect(useToastStore.getState().toasts.find((t: any) => t.id === id)).toBeUndefined();
  });
});
