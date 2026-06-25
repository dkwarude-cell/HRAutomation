'use client'
import { useQuery } from '@tanstack/react-query'
import { Zap, Clock, Target, TrendingUp, Users } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  LineChart, Line, Cell, PieChart, Pie, Legend
} from 'recharts'
import api from '@/lib/api'

const comparisonData = [
  { metric: 'Time to Shortlist', aria: 4.5, manual: 48, unit: 'hours' },
  { metric: 'Candidates Reviewed', aria: 200, manual: 20, unit: '/role' },
  { metric: 'Outreach Open Rate', aria: 68, manual: 22, unit: '%' },
  { metric: 'Match Accuracy', aria: 87, manual: 45, unit: '%' },
]

const scoreHistogram = [
  { range: '50-60', count: 3 },
  { range: '60-70', count: 8 },
  { range: '70-75', count: 12 },
  { range: '75-80', count: 15 },
  { range: '80-85', count: 9 },
  { range: '85-90', count: 6 },
  { range: '90-100', count: 4 },
]

const timelineData = [
  { week: 'W1', candidates: 12, evaluations: 8, outreach: 3 },
  { week: 'W2', candidates: 28, evaluations: 22, outreach: 8 },
  { week: 'W3', candidates: 35, evaluations: 31, outreach: 14 },
  { week: 'W4', candidates: 50, evaluations: 45, outreach: 20 },
]

const hireQuality = [
  { candidate: 'Rahul Sharma', role: 'Senior Backend Engineer', score: 92, outcome: 'Hired' },
  { candidate: 'Neha Joshi', role: 'ML Engineer', score: 88, outcome: 'Offer Sent' },
  { candidate: 'Arjun Reddy', role: 'Senior Backend Engineer', score: 85, outcome: 'Interviewing' },
  { candidate: 'Aman Gupta', role: 'Backend Engineer', score: 83, outcome: 'Shortlisted' },
  { candidate: 'Priya Nair', role: 'Frontend Engineer', score: 79, outcome: 'Screening' },
]

export default function AnalyticsPage() {
  const { data: metrics } = useQuery({
    queryKey: ['dashboard', 'metrics'],
    queryFn: async () => {
      const res = await api.get('/dashboard/metrics')
      return res.data
    },
  })

  return (
    <div className="space-y-5 max-w-[1400px]">
      <div className="grid grid-cols-4 gap-4">
        {[
          { label: 'Time Saved', value: '43.5h', sub: 'vs manual process', icon: <Clock className="w-5 h-5" />, color: '#22D3EE' },
          { label: 'Match Accuracy', value: '87%', sub: 'ARIA vs 45% manual', icon: <Target className="w-5 h-5" />, color: '#7C3AED' },
          { label: 'Pipeline Velocity', value: '10×', sub: 'faster shortlisting', icon: <Zap className="w-5 h-5" />, color: '#4ADE80' },
          { label: 'Candidate NPS', value: '72', sub: 'personalized outreach', icon: <TrendingUp className="w-5 h-5" />, color: '#FACC15' },
        ].map(({ label, value, sub, icon, color }) => (
          <div key={label} className="bg-card border border-border rounded-xl p-5">
            <div className="flex items-start justify-between mb-3">
              <p className="text-text-secondary text-sm">{label}</p>
              <div className="w-9 h-9 rounded-lg flex items-center justify-center" style={{ backgroundColor: `${color}20` }}>
                <span style={{ color }}>{icon}</span>
              </div>
            </div>
            <p className="text-text-primary text-3xl font-bold">{value}</p>
            <p className="text-text-muted text-xs mt-1">{sub}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-5">
        <div className="bg-card border border-border rounded-xl p-5">
          <h3 className="text-text-primary font-semibold mb-4">ARIA vs Manual Recruitment</h3>
          <div className="space-y-4">
            {comparisonData.map((item) => (
              <div key={item.metric}>
                <div className="flex items-center justify-between mb-1">
                  <span className="text-text-secondary text-xs">{item.metric}</span>
                  <span className="text-text-muted text-xs">{item.unit}</span>
                </div>
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-purple-400 text-xs w-12 text-right">ARIA</span>
                    <div className="flex-1 h-2 bg-elevated rounded-full overflow-hidden">
                      <div
                        className="h-full bg-purple-600 rounded-full"
                        style={{ width: `${Math.min(100, (item.aria / Math.max(item.aria, item.manual)) * 100)}%` }}
                      />
                    </div>
                    <span className="text-purple-300 text-xs font-semibold w-12">{item.aria}{item.unit}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="text-text-muted text-xs w-12 text-right">Manual</span>
                    <div className="flex-1 h-2 bg-elevated rounded-full overflow-hidden">
                      <div
                        className="h-full bg-border rounded-full"
                        style={{ width: `${Math.min(100, (item.manual / Math.max(item.aria, item.manual)) * 100)}%` }}
                      />
                    </div>
                    <span className="text-text-muted text-xs w-12">{item.manual}{item.unit}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-card border border-border rounded-xl p-5">
          <h3 className="text-text-primary font-semibold mb-4">Match Score Distribution</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={scoreHistogram}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2A2550" vertical={false} />
              <XAxis dataKey="range" tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: '#13102E', border: '1px solid #2A2550', borderRadius: 8, color: '#F1F0FF' }}
                cursor={{ fill: '#2A2550' }}
              />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {scoreHistogram.map((entry, index) => {
                  const score = parseInt(entry.range.split('-')[0])
                  const color = score >= 85 ? '#4ADE80' : score >= 75 ? '#7C3AED' : score >= 65 ? '#22D3EE' : '#FACC15'
                  return <Cell key={index} fill={color} />
                })}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-card border border-border rounded-xl p-5">
        <h3 className="text-text-primary font-semibold mb-4">Pipeline Activity Over Time</h3>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={timelineData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2A2550" />
            <XAxis dataKey="week" tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ background: '#13102E', border: '1px solid #2A2550', borderRadius: 8, color: '#F1F0FF' }}
            />
            <Legend wrapperStyle={{ color: '#A09DC0', fontSize: 11 }} />
            <Line type="monotone" dataKey="candidates" stroke="#22D3EE" strokeWidth={2} dot={false} name="Candidates" />
            <Line type="monotone" dataKey="evaluations" stroke="#7C3AED" strokeWidth={2} dot={false} name="Evaluations" />
            <Line type="monotone" dataKey="outreach" stroke="#EC4899" strokeWidth={2} dot={false} name="Outreach" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-border flex items-center justify-between">
          <h3 className="text-text-primary font-semibold">Top Hire Quality Outcomes</h3>
          <span className="text-text-muted text-xs">ARIA-sourced candidates</span>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-text-muted text-xs border-b border-border">
              <th className="text-left px-5 py-3 font-medium">Candidate</th>
              <th className="text-left px-4 py-3 font-medium">Role</th>
              <th className="text-left px-4 py-3 font-medium">ARIA Score</th>
              <th className="text-left px-4 py-3 font-medium">Outcome</th>
            </tr>
          </thead>
          <tbody>
            {hireQuality.map((row, i) => (
              <tr key={i} className="border-b border-border/40 hover:bg-elevated/30 transition-colors">
                <td className="px-5 py-3 text-text-primary font-medium">{row.candidate}</td>
                <td className="px-4 py-3 text-text-secondary text-xs">{row.role}</td>
                <td className="px-4 py-3">
                  <span className="font-bold" style={{
                    color: row.score >= 90 ? '#4ADE80' : row.score >= 80 ? '#7C3AED' : '#22D3EE'
                  }}>
                    {row.score}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                    row.outcome === 'Hired' ? 'bg-green-400/10 text-green-400' :
                    row.outcome === 'Offer Sent' ? 'bg-cyan-400/10 text-cyan-400' :
                    row.outcome === 'Interviewing' ? 'bg-purple-400/10 text-purple-400' :
                    'bg-yellow-400/10 text-yellow-400'
                  }`}>
                    {row.outcome}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
