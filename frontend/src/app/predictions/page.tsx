'use client'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { TrendingUp, X, Check, AlertTriangle, Calendar, Zap } from 'lucide-react'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts'
import api from '@/lib/api'

interface Prediction {
  id: string
  role_title: string
  department?: string
  predicted_month: string
  confidence: number
  signals: string[]
  reasoning?: string
  status: string
}

const forecastData = [
  { month: 'Jul 26', devops: 60, design: 40, data: 20 },
  { month: 'Aug 26', devops: 87, design: 50, data: 30 },
  { month: 'Sep 26', devops: 72, design: 73, data: 40 },
  { month: 'Oct 26', devops: 65, design: 68, data: 45 },
  { month: 'Nov 26', devops: 55, design: 60, data: 55 },
  { month: 'Dec 26', devops: 48, design: 52, data: 61 },
]

function ConfidenceBadge({ confidence }: { confidence: number }) {
  const color = confidence >= 80 ? '#4ADE80' : confidence >= 60 ? '#FACC15' : '#F87171'
  return (
    <span
      className="text-sm font-bold px-3 py-1 rounded-full"
      style={{ backgroundColor: `${color}20`, color }}
    >
      {confidence}%
    </span>
  )
}

export default function PredictionsPage() {
  const queryClient = useQueryClient()

  const { data: predictions, isLoading } = useQuery<Prediction[]>({
    queryKey: ['predictions'],
    queryFn: async () => {
      const res = await api.get('/predictions')
      return res.data
    },
  })

  const handleDismiss = async (id: string) => {
    await api.post(`/predictions/${id}/dismiss`)
    queryClient.invalidateQueries({ queryKey: ['predictions'] })
  }

  const handleConfirm = async (id: string) => {
    await api.post(`/predictions/${id}/confirm`)
    queryClient.invalidateQueries({ queryKey: ['predictions'] })
  }

  return (
    <div className="space-y-5 max-w-[1200px]">
      <div className="grid grid-cols-3 gap-4">
        {isLoading ? (
          [...Array(3)].map((_, i) => (
            <div key={i} className="h-40 bg-card border border-border rounded-xl animate-pulse" />
          ))
        ) : (
          predictions?.slice(0, 3).map((pred) => (
            <div key={pred.id} className="bg-card border border-yellow-500/30 rounded-xl p-5">
              <div className="flex items-start justify-between mb-3">
                <div className="w-9 h-9 rounded-lg bg-yellow-500/20 flex items-center justify-center">
                  <AlertTriangle className="w-5 h-5 text-yellow-400" />
                </div>
                <ConfidenceBadge confidence={pred.confidence} />
              </div>
              <p className="text-text-primary font-semibold">{pred.role_title}</p>
              <p className="text-text-muted text-xs mt-0.5">{pred.department}</p>
              <div className="flex items-center gap-1.5 mt-2 text-text-secondary text-xs">
                <Calendar className="w-3.5 h-3.5" />
                {pred.predicted_month}
              </div>
            </div>
          ))
        )}
      </div>

      <div className="bg-card border border-border rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-text-primary font-semibold">Hiring Demand Forecast</h3>
          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5"><span className="w-3 h-1 rounded bg-cyan-400 inline-block"></span>DevOps</div>
            <div className="flex items-center gap-1.5"><span className="w-3 h-1 rounded bg-purple-400 inline-block"></span>Design</div>
            <div className="flex items-center gap-1.5"><span className="w-3 h-1 rounded bg-green-400 inline-block"></span>Data Eng.</div>
          </div>
        </div>
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={forecastData}>
            <defs>
              <linearGradient id="devops" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#22D3EE" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#22D3EE" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="design" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#7C3AED" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#7C3AED" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="data" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#4ADE80" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#4ADE80" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#2A2550" />
            <XAxis dataKey="month" tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} domain={[0, 100]} />
            <Tooltip
              contentStyle={{ background: '#13102E', border: '1px solid #2A2550', borderRadius: 8, color: '#F1F0FF' }}
            />
            <Area type="monotone" dataKey="devops" stroke="#22D3EE" fill="url(#devops)" strokeWidth={2} />
            <Area type="monotone" dataKey="design" stroke="#7C3AED" fill="url(#design)" strokeWidth={2} />
            <Area type="monotone" dataKey="data" stroke="#4ADE80" fill="url(#data)" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-border">
          <h3 className="text-text-primary font-semibold">Prediction Details</h3>
        </div>
        <div className="divide-y divide-border">
          {isLoading ? (
            [...Array(3)].map((_, i) => <div key={i} className="h-24 animate-pulse bg-elevated/10" />)
          ) : predictions?.length === 0 ? (
            <div className="text-center py-8 text-text-muted text-sm">No predictions yet. Run the Predictor agent.</div>
          ) : (
            predictions?.map((pred) => (
              <div key={pred.id} className="p-5">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <p className="text-text-primary font-semibold">{pred.role_title}</p>
                      <span className="text-text-muted text-xs">{pred.department}</span>
                      <ConfidenceBadge confidence={pred.confidence} />
                      <div className="flex items-center gap-1 text-text-muted text-xs">
                        <Calendar className="w-3.5 h-3.5" />
                        {pred.predicted_month}
                      </div>
                    </div>
                    {pred.reasoning && (
                      <p className="text-text-secondary text-xs mb-3 leading-relaxed">{pred.reasoning}</p>
                    )}
                    <div className="flex flex-wrap gap-2">
                      {pred.signals.map((signal, i) => (
                        <span key={i} className="flex items-center gap-1 text-[10px] bg-elevated text-text-muted px-2 py-1 rounded border border-border">
                          <Zap className="w-2.5 h-2.5 text-yellow-400" />
                          {signal}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button
                      onClick={() => handleConfirm(pred.id)}
                      className="flex items-center gap-1.5 bg-green-500/20 hover:bg-green-500/30 text-green-400 border border-green-500/30 text-xs px-3 py-1.5 rounded-lg transition-colors"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Confirm
                    </button>
                    <button
                      onClick={() => handleDismiss(pred.id)}
                      className="flex items-center gap-1.5 bg-elevated hover:bg-red-500/10 text-text-muted hover:text-red-400 border border-border hover:border-red-500/30 text-xs px-3 py-1.5 rounded-lg transition-colors"
                    >
                      <X className="w-3.5 h-3.5" />
                      Dismiss
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
