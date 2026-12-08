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
        <h2 className="text-xl font-bold text-gray-800">Alerts</h2>
        <label className="flex items-center gap-2 text-sm text-gray-600 cursor-pointer">
          <input
            type="checkbox"
            checked={unackOnly}
            onChange={e => setUnackOnly(e.target.checked)}
            className="rounded"
          />
          Unacknowledged only
        </label>
      </div>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs uppercase">
            <tr>
              {['ID', 'Type', 'Sent At', 'Status', 'Ack At', 'Action'].map(h => (
                <th key={h} className="px-4 py-3 text-left">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {isLoading ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-400">Loading...</td></tr>
            ) : alerts.length === 0 ? (
              <tr><td colSpan={6} className="px-4 py-6 text-center text-gray-400">No alerts</td></tr>
            ) : alerts.map(a => (
              <tr key={a.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-gray-500 text-xs">{a.id}</td>
                <td className="px-4 py-3"><Badge value={a.type} /></td>
                <td className="px-4 py-3 text-gray-500 text-xs">
                  {new Date(a.sent_at).toLocaleString()}
                </td>
                <td className="px-4 py-3">
                  <Badge value={a.acknowledged ? 'acknowledged' : 'pending'} />
                </td>
                <td className="px-4 py-3 text-gray-400 text-xs">
                  {a.ack_at ? new Date(a.ack_at).toLocaleString() : '—'}
                </td>
                <td className="px-4 py-3">
                  {!a.acknowledged && (
                    <button
                      onClick={() => ackMut.mutate(a.id)}
                      disabled={ackMut.isPending}
                      className="text-blue-600 hover:underline text-xs disabled:opacity-50"
                    >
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
