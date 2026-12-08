interface Props {
  label: string
  value: number | string
  color?: string
}

export default function StatCard({ label, value, color = 'bg-blue-500' }: Props) {
  return (
    <div className="bg-white rounded-xl shadow p-5 flex items-center gap-4">
      <div className={`${color} rounded-lg p-3 text-white text-2xl`}>{value}</div>
      <p className="text-gray-500 text-sm font-medium">{label}</p>
    </div>
  )
}
