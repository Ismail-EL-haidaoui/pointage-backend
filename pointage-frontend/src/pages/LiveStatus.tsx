import { useState, useEffect, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getTodayStats } from '../api'

interface LiveEvent {
  id: number
  type: string
  ts: string
  decision?: string
  name?: string
  category?: string
  score?: number
  state?: string
  embeddings_count?: number
  count?: number
  status?: string
}

const cfg: Record<string, { icon: string; label: (e: LiveEvent) => string; border: string }> = {
  authorized: { icon: '✅', label: e => `Authorized — ${e.name ?? ''}`,             border: 'border-l-green-400' },
  forbidden:  { icon: '⛔', label: e => `Forbidden — ${e.name ?? ''}`,              border: 'border-l-red-400' },
  unknown:    { icon: '❓', label: () => 'Unknown person — not registered',          border: 'border-l-gray-300' },
  capturing:  { icon: '📸', label: e => `Enrolling — ${e.embeddings_count ?? 0}/15 frames captured`, border: 'border-l-blue-400' },
  done:       { icon: '🎉', label: () => 'Enrollment complete',                      border: 'border-l-green-400' },
  failed:     { icon: '❌', label: () => 'Enrollment failed',                        border: 'border-l-red-400' },
  gallery:    { icon: '🗂️', label: e => `Gallery updated — ${e.count ?? 0} people`, border: 'border-l-purple-400' },
  online:     { icon: '🟢', label: () => 'Pi connected',                             border: 'border-l-green-400' },
  offline:    { icon: '🔴', label: () => 'Pi disconnected',                          border: 'border-l-red-400' },
}

function getEventCfg(e: LiveEvent) {
  if (e.type === 'identify' && e.decision)   return cfg[e.decision]
  if (e.type === 'enroll_status' && e.state) return cfg[e.state]
  if (e.type === 'gallery_state')            return cfg['gallery']
  if (e.type === 'pi_status' && e.status)    return cfg[e.status]
  return { icon: '•', label: () => e.type, border: 'border-l-gray-200' }
}

export default function LiveStatus() {
  const [events, setEvents] = useState<LiveEvent[]>([])
  const [piOnline, setPiOnline] = useState<boolean | null>(null)
  const [connected, setConnected] = useState(false)
  const idRef = useRef(0)
  const token = localStorage.getItem('token')

  const { data: stats } = useQuery({
    queryKey: ['log-stats-today'],
    queryFn: () => getTodayStats().then(r => r.data),
    refetchInterval: 30_000,
  })

  useEffect(() => {
    if (!token) return
    const es = new EventSource(`/api/live/stream?token=${token}`)
    es.onopen = () => setConnected(true)
    es.onerror = () => setConnected(false)
    es.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        const event: LiveEvent = { ...data, id: idRef.current++ }
        if (event.type === 'pi_status') setPiOnline(event.status === 'online')
        setEvents(prev => [event, ...prev].slice(0, 50))
      } catch {}
    }
    return () => es.close()
  }, [token])

  function fmt(ts: string) {
    return new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">Live Status</h2>
          <p className="text-sm text-gray-400 mt-1">Real-time feed from the Raspberry Pi</p>
        </div>
        <div className="flex items-center gap-2">
          <div className={`flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-full font-medium ${connected ? 'bg-blue-50 text-blue-600' : 'bg-gray-100 text-gray-400'}`}>
            <span className={`w-1.5 h-1.5 rounded-full ${connected ? 'bg-blue-500 animate-pulse' : 'bg-gray-400'}`} />
            {connected ? 'Live' : 'Connecting...'}
          </div>
          <div className={`flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-full font-medium ${
            piOnline === true ? 'bg-green-50 text-green-700' : piOnline === false ? 'bg-red-50 text-red-600' : 'bg-gray-100 text-gray-400'
          }`}>
            <span className={`w-1.5 h-1.5 rounded-full ${piOnline === true ? 'bg-green-500 animate-pulse' : piOnline === false ? 'bg-red-500' : 'bg-gray-400'}`} />
            {piOnline === true ? 'Pi Online' : piOnline === false ? 'Pi Offline' : 'Pi Unknown'}
          </div>
        </div>
      </div>

      {stats && (
        <div className="grid grid-cols-3 gap-3 mb-6">
          {([
            { label: 'Authorized today', value: stats.authorized, color: 'text-green-600', bg: 'bg-green-50 border-green-100' },
            { label: 'Forbidden today',  value: stats.forbidden,  color: 'text-red-600',   bg: 'bg-red-50 border-red-100' },
            { label: 'Unknown today',    value: stats.unknown,    color: 'text-gray-600',  bg: 'bg-gray-50 border-gray-100' },
          ] as const).map(s => (
            <div key={s.label} className={`${s.bg} rounded-xl p-4 border`}>
              <p className={`text-2xl font-bold ${s.color}`}>{s.value}</p>
              <p className="text-xs text-gray-500 mt-0.5">{s.label}</p>
            </div>
          ))}
        </div>
      )}

      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
          <span className="text-sm font-semibold text-gray-700">Event Feed</span>
          <button onClick={() => setEvents([])}
            className="text-xs text-gray-400 hover:text-gray-600 transition-colors px-2 py-1 rounded hover:bg-gray-100">
            Clear
          </button>
        </div>
        <div className="divide-y divide-gray-50 max-h-[500px] overflow-y-auto">
          {events.length === 0 ? (
            <div className="px-4 py-10 text-center text-gray-400 text-sm">
              Waiting for events from the Pi...
            </div>
          ) : events.map(event => {
            const c = getEventCfg(event)
            return (
              <div key={event.id} className={`flex items-center gap-3 px-4 py-3 border-l-2 ${c.border} animate-slide-in`}>
                <span className="text-lg flex-shrink-0">{c.icon}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-gray-800">{c.label(event)}</p>
                  {event.score != null && (
                    <p className="text-xs text-gray-400 mt-0.5">confidence {(event.score * 100).toFixed(1)}%</p>
                  )}
                  {event.category && event.type === 'identify' && event.decision === 'authorized' && (
                    <p className="text-xs text-gray-400 mt-0.5 capitalize">{event.category}</p>
                  )}
                </div>
                <span className="text-xs text-gray-400 flex-shrink-0 font-mono">{fmt(event.ts)}</span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
