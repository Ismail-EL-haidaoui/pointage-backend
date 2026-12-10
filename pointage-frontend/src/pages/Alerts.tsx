import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getAlerts, acknowledgeAlert } from '../api'
import Badge from '../components/Badge'
import type { Alert } from '../types'

export default function Alerts() {
  const qc = useQueryClient()
  const [unackOnly, setUnackOnly] = useState(true)

  const { data: alerts = [], isLoading } = useQuery<Alert[]>({
    queryKey: ['alerts', unackOnly],
    queryFn: () => getAlerts({ unacknowledged_only: unackOnly }).then(r => r.data),
    refetchInterval: 10_000,
  })

  const ackMut = useMutation({
    mutationFn: (id: number) => acknowledgeAlert(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alerts'] }),
  })

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">Alerts</h2>
          <p className="text-sm text-gray-400 mt-1">Security events requiring attention</p>
        </div>
        <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer select-none">
          <div onClick={() => setUnackOnly(v => !v)}
            className={`w-9 h-5 rounded-full transition-colors duration-200 cursor-pointer flex items-center ${unackOnly ? 'bg-blue-500' : 'bg-gray-300'}`}>
            <div className={`w-4 h-4 bg-white rounded-full shadow mx-0.5 transition-transform duration-200 ${unackOnly ? 'translate-x-4' : 'translate-x-0'}`} />
          </div>
          <span>Unacknowledged only</span>
        </label>
      </div>
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase tracking-wider">
            <tr>{['ID', 'Type', 'Sent At', 'Status', 'Ack At', 'Action'].map(h => (
              <th key={h} className="px-4 py-3 text-left font-semibold">{h}</th>
            ))}</tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {isLoading ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">Loading...</td></tr>
            ) : alerts.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                {unackOnly ? '✅ No pending alerts' : 'No alerts found'}
              </td></tr>
            ) : alerts.map(a => (
              <tr key={a.id} className={`hover:bg-gray-50/50 transition-colors duration-100 ${!a.acknowledged ? 'border-l-2 border-l-red-400' : ''}`}>
                <td className="px-4 py-3 text-gray-400 text-xs font-mono">#{a.id}</td>
                <td className="px-4 py-3"><Badge value={a.type} /></td>
                <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">{new Date(a.sent_at).toLocaleString()}</td>
                <td className="px-4 py-3"><Badge value={a.acknowledged ? 'acknowledged' : 'pending'} /></td>
                <td className="px-4 py-3 text-gray-400 text-xs whitespace-nowrap">{a.ack_at ? new Date(a.ack_at).toLocaleString() : '—'}</td>
                <td className="px-4 py-3">
                  {!a.acknowledged && (
                    <button onClick={() => ackMut.mutate(a.id)} disabled={ackMut.isPending}
                      className="text-xs bg-blue-50 text-blue-600 hover:bg-blue-100 px-2.5 py-1 rounded-md font-medium transition-colors disabled:opacity-50">
                      Acknowledge
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
