import { useQuery } from '@tanstack/react-query'
import { getDashboardSummary } from '../api'
import StatCard from '../components/StatCard'
import type { DashboardSummary } from '../types'

export default function Dashboard() {
  const { data, isLoading } = useQuery<DashboardSummary>({
    queryKey: ['dashboard'],
    queryFn: () => getDashboardSummary().then(r => r.data),
    refetchInterval: 30_000,
  })

  if (isLoading) return <p className="text-gray-500">Loading...</p>

  return (
    <div>
      <h2 className="text-xl font-bold text-gray-800 mb-6">Dashboard</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Users"      value={data?.total_users ?? 0}    color="bg-blue-500" />
        <StatCard label="Enrolled Users"   value={data?.enrolled_users ?? 0} color="bg-green-500" />
        <StatCard label="Today Passages"   value={data?.today_passages ?? 0} color="bg-purple-500" />
        <StatCard label="Pending Alerts"   value={data?.pending_alerts ?? 0} color="bg-red-500" />
      </div>
    </div>
  )
}
