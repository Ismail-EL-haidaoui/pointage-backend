interface Props {
  label: string
  value: number | string
  icon: string
  color?: string
  sub?: string
}

export default function StatCard({ label, value, icon, color = 'bg-blue-500', sub }: Props) {
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-5 flex items-center gap-4 hover:shadow-md hover:-translate-y-0.5 transition-all duration-200">
      <div className={`${color} rounded-xl p-3 text-white text-xl flex-shrink-0`}>{icon}</div>
      <div>
        <p className="text-2xl font-bold text-gray-800">{value}</p>
        <p className="text-gray-500 text-sm">{label}</p>
        {sub && <p className="text-xs text-gray-400 mt-0.5">{sub}</p>}
      </div>
    </div>
  )
}
