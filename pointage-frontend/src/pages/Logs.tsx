import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getLogs } from '../api'
import Badge from '../components/Badge'
import type { AccessLog } from '../types'

const DECISIONS = ['', 'authorized', 'forbidden', 'unknown']
const decisionIcon: Record<string, string> = { authorized: '✅', forbidden: '⛔', unknown: '❓' }

export default function Logs() {
  const [decision, setDecision] = useState('')
  const [page, setPage] = useState(0)
  const limit = 50

  const { data: logs = [], isLoading } = useQuery<AccessLog[]>({
    queryKey: ['logs', decision, page],
    queryFn: () => getLogs({ decision: decision || undefined, limit, offset: page * limit }).then(r => r.data),
    refetchInterval: 15_000,
  })

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-800">Access Logs</h2>
        <p className="text-sm text-gray-400 mt-1">All face recognition events</p>
      </div>
      <div className="flex gap-2 mb-4">
        {DECISIONS.map(d => (
          <button key={d} onClick={() => { setDecision(d); setPage(0) }}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all duration-150 ${
              decision === d ? 'bg-blue-600 text-white shadow-sm' : 'bg-white text-gray-600 border border-gray-200 hover:border-blue-300 hover:text-blue-600'
            }`}>
            {d ? `${decisionIcon[d]} ${d}` : 'All'}
          </button>
        ))}
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider">
            <tr>{['Time', 'User ID', 'Decision', 'Score', 'Req ID'].map(h => (
              <th key={h} className="px-4 py-3 text-left font-semibold">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {isLoading ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>
            ) : logs.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-8 text-center text-gray-400">No logs found</td></tr>
            ) : logs.map(l => (
              <tr key={l.id} className="hover:bg-blue-50/30 transition-colors duration-100">
                <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">{new Date(l.ts).toLocaleString()}</td>
                <td className="px-4 py-3 font-mono text-xs text-gray-500">{l.user_id ? l.user_id.slice(0,8)+'...' : '—'}</td>
                <td className="px-4 py-3"><Badge value={l.decision} /></td>
                <td className="px-4 py-3 text-gray-500 font-mono text-xs">{l.score != null ? l.score.toFixed(3) : '—'}</td>
                <td className="px-4 py-3 font-mono text-xs text-gray-300">{l.req_id ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex gap-2 mt-4 justify-end items-center">
        <button onClick={() => setPage(p => Math.max(0,p-1))} disabled={page===0}
          className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-30 hover:bg-gray-50 transition-colors">← Prev</button>
        <span className="text-sm text-gray-400 px-2">Page {page+1}</span>
        <button onClick={() => setPage(p => p+1)} disabled={logs.length < limit}
          className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-30 hover:bg-gray-50 transition-colors">Next →</button>
      </div>
    </div>
  )
}
