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

  if (isLoading) return (
    <div className="flex items-center justify-center h-32">
      <div className="w-6 h-6 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
    </div>
  )

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-800">Dashboard</h2>
        <p className="text-sm text-gray-400 mt-1">Overview of the attendance system</p>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Users"    value={data?.total_users ?? 0}    icon="👥" color="bg-blue-500" />
        <StatCard label="Enrolled Users" value={data?.enrolled_users ?? 0} icon="✅" color="bg-emerald-500" />
        <StatCard label="Today Passages" value={data?.today_passages ?? 0} icon="🚶" color="bg-purple-500" />
        <StatCard label="Pending Alerts" value={data?.pending_alerts ?? 0} icon="🔔" color="bg-red-500" />
      </div>
    </div>
  )
}
