import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getLogs } from '../api'
import Badge from '../components/Badge'
import type { AccessLog } from '../types'

const DECISIONS = ['', 'authorized', 'forbidden', 'unknown']

export default function Logs() {
  const [decision, setDecision] = useState('')
  const [page, setPage] = useState(0)
  const limit = 50

  const { data: logs = [], isLoading } = useQuery<AccessLog[]>({
    queryKey: ['logs', decision, page],
    queryFn: () =>
      getLogs({ decision: decision || undefined, limit, offset: page * limit }).then(r => r.data),
    refetchInterval: 15_000,
  })

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Access Logs</h2>

      {/* Filters */}
      <div className="flex gap-3 mb-4">
        {DECISIONS.map(d => (
          <button
            key={d}
            onClick={() => { setDecision(d); setPage(0) }}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              decision === d
                ? 'bg-blue-600 text-white'
                : 'bg-white text-gray-600 border border-gray-300 hover:bg-gray-50'
            }`}
          >
            {d || 'All'}
          </button>
        ))}
      </div>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase">
            <tr>
              {['Time', 'User ID', 'Decision', 'Score', 'Req ID'].map(h => (
                <th key={h} className="px-4 py-3 text-left">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-gray-400">Loading...</td></tr>
            ) : logs.length === 0 ? (
              <tr><td colSpan={5} className="px-4 py-6 text-center text-gray-400">No logs found</td></tr>
            ) : logs.map(l => (
              <tr key={l.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-gray-500 text-xs">
                  {new Date(l.ts).toLocaleString()}
                </td>
                <td className="px-4 py-3 font-mono text-xs">{l.user_id ?? '—'}</td>
                <td className="px-4 py-3"><Badge value={l.decision} /></td>
                <td className="px-4 py-3 text-gray-500">
                  {l.score != null ? l.score.toFixed(3) : '—'}
                </td>
                <td className="px-4 py-3 font-mono text-xs text-gray-400">{l.req_id ?? '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex gap-3 mt-4 justify-end">
        <button
          onClick={() => setPage(p => Math.max(0, p - 1))}
          disabled={page === 0}
          className="px-3 py-1.5 text-sm border rounded-lg disabled:opacity-40 hover:bg-gray-50"
        >
          ← Prev
        </button>
        <span className="text-sm text-gray-500 self-center">Page {page + 1}</span>
        <button
          onClick={() => setPage(p => p + 1)}
          disabled={logs.length < limit}
          className="px-3 py-1.5 text-sm border rounded-lg disabled:opacity-40 hover:bg-gray-50"
        >
          Next →
        </button>
      </div>
    </div>
  )
}
