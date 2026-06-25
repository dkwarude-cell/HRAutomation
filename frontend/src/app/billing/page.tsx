'use client'
import { CreditCard, Check, Zap } from 'lucide-react'

const usage = [
  { label: 'Candidates indexed', current: 4823, limit: 10000 },
  { label: 'AI evaluations', current: 1247, limit: 5000 },
  { label: 'Outreach messages sent', current: 386, limit: 1500 },
  { label: 'Team members', current: 3, limit: 10 },
]

const history = [
  { date: '2026-06-01', amount: '$499.00', status: 'Paid', invoice: 'INV-0042' },
  { date: '2026-05-01', amount: '$499.00', status: 'Paid', invoice: 'INV-0041' },
  { date: '2026-04-01', amount: '$499.00', status: 'Paid', invoice: 'INV-0040' },
  { date: '2026-03-01', amount: '$499.00', status: 'Paid', invoice: 'INV-0039' },
]

const plans = [
  { name: 'Starter', price: 99, features: ['1,000 candidates', '500 evaluations', '1 user', 'Email outreach'] },
  { name: 'Growth', price: 499, current: true, features: ['10,000 candidates', '5,000 evaluations', '10 users', 'A/B testing', 'API access'] },
  { name: 'Enterprise', price: 'Custom', features: ['Unlimited candidates', 'Custom integrations', 'SAML SSO', 'Dedicated success manager', 'SLA'] },
]

export default function BillingPage() {
  return (
    <div className="max-w-6xl space-y-6">
      <div>
        <h1 className="text-text-primary text-2xl font-bold">Billing & Usage</h1>
        <p className="text-text-muted text-sm mt-1">Track your plan, payment method, and usage limits.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Current plan */}
        <div className="bg-card border border-purple-600/30 rounded-xl p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <p className="text-text-muted text-xs uppercase tracking-wider">Current plan</p>
              <p className="text-text-primary text-2xl font-bold mt-1">Growth</p>
            </div>
            <Zap className="w-7 h-7 text-purple-400" />
          </div>
          <p className="text-text-secondary text-sm">$499 / month · Renews July 1, 2026</p>
          <button className="mt-4 w-full px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white rounded-lg text-sm font-medium">
            Upgrade to Enterprise
          </button>
        </div>

        {/* Payment method */}
        <div className="bg-card border border-border rounded-xl p-5">
          <p className="text-text-muted text-xs uppercase tracking-wider mb-2">Payment method</p>
          <div className="flex items-center gap-3 p-3 bg-elevated rounded-lg">
            <CreditCard className="w-6 h-6 text-purple-400" />
            <div>
              <p className="text-text-primary text-sm font-semibold">Visa ending in 4242</p>
              <p className="text-text-muted text-xs">Expires 09/27</p>
            </div>
          </div>
          <button className="mt-3 text-purple-400 hover:text-purple-300 text-sm font-medium">Update payment method</button>
        </div>
      </div>

      {/* Usage bars */}
      <div className="bg-card border border-border rounded-xl p-5">
        <h2 className="text-text-primary font-semibold mb-4">Usage this billing period</h2>
        <div className="space-y-3">
          {usage.map((u) => {
            const pct = Math.min(100, (u.current / u.limit) * 100)
            const color = pct > 80 ? 'bg-red-500' : pct > 60 ? 'bg-yellow-500' : 'bg-purple-500'
            return (
              <div key={u.label}>
                <div className="flex items-center justify-between mb-1">
                  <p className="text-text-secondary text-sm">{u.label}</p>
                  <p className="text-text-muted text-xs">{u.current.toLocaleString()} / {u.limit.toLocaleString()}</p>
                </div>
                <div className="h-2 bg-elevated rounded-full overflow-hidden">
                  <div className={`h-full ${color} rounded-full`} style={{ width: `${pct}%` }} />
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* History */}
      <div className="bg-card border border-border rounded-xl">
        <div className="px-5 py-4 border-b border-border">
          <h2 className="text-text-primary font-semibold">Billing history</h2>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-border">
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Date</th>
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Amount</th>
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Status</th>
              <th className="text-left text-text-muted text-xs uppercase tracking-wider px-5 py-3">Invoice</th>
            </tr>
          </thead>
          <tbody>
            {history.map((h) => (
              <tr key={h.invoice} className="border-b border-border last:border-0 hover:bg-elevated/50">
                <td className="px-5 py-3 text-text-secondary text-sm">{h.date}</td>
                <td className="px-5 py-3 text-text-primary text-sm font-medium">{h.amount}</td>
                <td className="px-5 py-3">
                  <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-green-500/20 text-green-300 border border-green-500/30">
                    {h.status}
                  </span>
                </td>
                <td className="px-5 py-3">
                  <button className="text-purple-400 hover:text-purple-300 text-sm">{h.invoice}</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Plans */}
      <div>
        <h2 className="text-text-primary text-lg font-semibold mb-3">Compare plans</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {plans.map((p) => (
            <div
              key={p.name}
              className={`p-5 rounded-xl border ${p.current ? 'bg-purple-600/10 border-purple-600/40' : 'bg-card border-border'}`}
            >
              <p className="text-text-primary text-lg font-bold">{p.name}</p>
              <p className="text-text-primary text-3xl font-bold mt-2">
                {typeof p.price === 'number' ? `$${p.price}` : p.price}
                {typeof p.price === 'number' && <span className="text-text-muted text-sm font-normal">/mo</span>}
              </p>
              <ul className="mt-4 space-y-2">
                {p.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-text-secondary text-sm">
                    <Check className="w-4 h-4 text-green-400 flex-shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>
              <button className={`mt-4 w-full px-4 py-2 rounded-lg text-sm font-medium ${p.current ? 'bg-elevated text-text-muted cursor-default' : 'bg-purple-600 hover:bg-purple-500 text-white'}`}>
                {p.current ? 'Current plan' : 'Switch to ' + p.name}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
