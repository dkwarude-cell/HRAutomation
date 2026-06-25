'use client'
import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Mail, Send, CheckCircle, Eye, TrendingUp } from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell
} from 'recharts'
import api from '@/lib/api'
import { formatTimeAgo } from '@/lib/utils'

interface Campaign {
  id: string
  name: string
  status: string
  sent_count: number
  opened_count: number
  replied_count: number
  created_at: string
}

interface Message {
  id: string
  candidate_id: string
  subject?: string
  body: string
  status: string
  sent_at?: string
  opened_at?: string
  created_at: string
}

const STATUS_COLORS: Record<string, string> = {
  draft: '#6B6890',
  approved: '#7C3AED',
  sent: '#22D3EE',
  opened: '#4ADE80',
  replied: '#FACC15',
}

export default function OutreachPage() {
  const [selectedCampaignId, setSelectedCampaignId] = useState<string | null>(null)
  const queryClient = useQueryClient()

  const { data: campaigns, isLoading: campaignsLoading } = useQuery<Campaign[]>({
    queryKey: ['campaigns'],
    queryFn: async () => {
      const res = await api.get('/outreach/campaigns')
      return res.data
    },
  })

  const { data: messages, isLoading: messagesLoading } = useQuery<Message[]>({
    queryKey: ['campaign-messages', selectedCampaignId],
    queryFn: async () => {
      if (!selectedCampaignId) return []
      const res = await api.get(`/outreach/campaigns/${selectedCampaignId}/messages`)
      return res.data
    },
    enabled: !!selectedCampaignId,
  })

  const selectedCampaign = campaigns?.find((c) => c.id === selectedCampaignId)

  const handleApprove = async (messageId: string) => {
    await api.patch(`/outreach/messages/${messageId}/approve`)
    queryClient.invalidateQueries({ queryKey: ['campaign-messages'] })
  }

  const handleSend = async (messageId: string) => {
    await api.patch(`/outreach/messages/${messageId}/send`)
    queryClient.invalidateQueries({ queryKey: ['campaign-messages', selectedCampaignId] })
    queryClient.invalidateQueries({ queryKey: ['campaigns'] })
  }

  const funnelData = selectedCampaign
    ? [
        { stage: 'Sent', value: selectedCampaign.sent_count, color: '#22D3EE' },
        { stage: 'Opened', value: selectedCampaign.opened_count, color: '#7C3AED' },
        { stage: 'Replied', value: selectedCampaign.replied_count, color: '#4ADE80' },
      ]
    : []

  return (
    <div className="flex gap-5 max-w-[1400px]">
      <div className="w-72 flex-shrink-0 space-y-3">
        <h3 className="text-text-secondary font-semibold text-sm px-1">Campaigns</h3>
        {campaignsLoading ? (
          [...Array(3)].map((_, i) => (
            <div key={i} className="h-24 bg-card border border-border rounded-xl animate-pulse" />
          ))
        ) : (
          campaigns?.map((campaign) => (
            <button
              key={campaign.id}
              onClick={() => setSelectedCampaignId(campaign.id)}
              className={`w-full text-left bg-card border rounded-xl p-4 transition-all ${
                selectedCampaignId === campaign.id
                  ? 'border-purple-600/50 bg-purple-600/10'
                  : 'border-border hover:border-purple-600/30'
              }`}
            >
              <div className="flex items-start justify-between mb-2">
                <p className="text-text-primary text-sm font-medium truncate pr-2">{campaign.name}</p>
                <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium flex-shrink-0 ${
                  campaign.status === 'active' ? 'bg-green-400/10 text-green-400' : 'bg-elevated text-text-muted'
                }`}>
                  {campaign.status}
                </span>
              </div>
              <div className="flex items-center gap-3 text-xs text-text-muted">
                <span>{campaign.sent_count} sent</span>
                <span>{campaign.opened_count} opened</span>
                <span>{campaign.replied_count} replied</span>
              </div>
              <p className="text-text-muted text-[10px] mt-1">{formatTimeAgo(campaign.created_at)}</p>
            </button>
          ))
        )}
        {campaigns?.length === 0 && (
          <p className="text-text-muted text-sm text-center py-4">No campaigns yet</p>
        )}
      </div>

      <div className="flex-1 space-y-5">
        {selectedCampaign ? (
          <>
            <div className="bg-card border border-border rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-text-primary font-semibold">{selectedCampaign.name}</h3>
                  <p className="text-text-muted text-xs mt-0.5">Engagement funnel</p>
                </div>
                <div className="flex items-center gap-4 text-sm">
                  <div className="text-center">
                    <p className="text-cyan-400 font-bold text-xl">{selectedCampaign.sent_count}</p>
                    <p className="text-text-muted text-xs">Sent</p>
                  </div>
                  <div className="text-center">
                    <p className="text-purple-400 font-bold text-xl">{selectedCampaign.opened_count}</p>
                    <p className="text-text-muted text-xs">Opened</p>
                  </div>
                  <div className="text-center">
                    <p className="text-green-400 font-bold text-xl">{selectedCampaign.replied_count}</p>
                    <p className="text-text-muted text-xs">Replied</p>
                  </div>
                </div>
              </div>
              <ResponsiveContainer width="100%" height={120}>
                <BarChart data={funnelData} barCategoryGap="40%">
                  <CartesianGrid strokeDasharray="3 3" stroke="#2A2550" vertical={false} />
                  <XAxis dataKey="stage" tick={{ fill: '#A09DC0', fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis hide />
                  <Tooltip
                    contentStyle={{ background: '#13102E', border: '1px solid #2A2550', borderRadius: 8, color: '#F1F0FF' }}
                    cursor={{ fill: '#2A2550' }}
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                    {funnelData.map((entry, index) => (
                      <Cell key={index} fill={entry.color} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-card border border-border rounded-xl overflow-hidden">
              <div className="px-5 py-4 border-b border-border">
                <h3 className="text-text-primary font-semibold">Messages</h3>
              </div>
              <div className="divide-y divide-border">
                {messagesLoading ? (
                  [...Array(3)].map((_, i) => (
                    <div key={i} className="p-5 h-24 animate-pulse bg-elevated/10" />
                  ))
                ) : messages?.length === 0 ? (
                  <div className="text-center py-8 text-text-muted text-sm">No messages in this campaign</div>
                ) : (
                  messages?.map((msg) => (
                    <div key={msg.id} className="p-5 hover:bg-elevated/30 transition-colors">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 mb-1">
                            <Mail className="w-4 h-4 text-text-muted flex-shrink-0" />
                            <p className="text-text-primary text-sm font-medium truncate">
                              {msg.subject || 'No subject'}
                            </p>
                            <span
                              className="text-[10px] px-1.5 py-0.5 rounded font-medium flex-shrink-0"
                              style={{
                                backgroundColor: `${STATUS_COLORS[msg.status] || '#6B6890'}20`,
                                color: STATUS_COLORS[msg.status] || '#6B6890',
                              }}
                            >
                              {msg.status}
                            </span>
                          </div>
                          <p className="text-text-muted text-xs line-clamp-2 ml-6">{msg.body}</p>
                          <p className="text-text-muted text-[10px] ml-6 mt-1">
                            {msg.sent_at ? `Sent ${formatTimeAgo(msg.sent_at)}` : formatTimeAgo(msg.created_at)}
                          </p>
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          {msg.status === 'draft' && (
                            <button
                              onClick={() => handleApprove(msg.id)}
                              className="flex items-center gap-1.5 bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 border border-purple-600/30 text-xs px-3 py-1.5 rounded-lg transition-colors"
                            >
                              <CheckCircle className="w-3.5 h-3.5" />
                              Approve
                            </button>
                          )}
                          {msg.status === 'approved' && (
                            <button
                              onClick={() => handleSend(msg.id)}
                              className="flex items-center gap-1.5 bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-400 border border-cyan-500/30 text-xs px-3 py-1.5 rounded-lg transition-colors"
                            >
                              <Send className="w-3.5 h-3.5" />
                              Send
                            </button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </>
        ) : (
          <div className="flex items-center justify-center h-64 text-text-muted">
            <div className="text-center">
              <Mail className="w-12 h-12 mx-auto mb-3 opacity-30" />
              <p>Select a campaign to view details</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
