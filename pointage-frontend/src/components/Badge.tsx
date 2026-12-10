const styles: Record<string, string> = {
  authorized:   'bg-green-100 text-green-700 ring-1 ring-green-200',
  forbidden:    'bg-red-100 text-red-700 ring-1 ring-red-200',
  unknown:      'bg-gray-100 text-gray-600 ring-1 ring-gray-200',
  active:       'bg-emerald-100 text-emerald-700 ring-1 ring-emerald-200',
  suspended:    'bg-orange-100 text-orange-700 ring-1 ring-orange-200',
  online:       'bg-green-100 text-green-700 ring-1 ring-green-200',
  offline:      'bg-gray-100 text-gray-500 ring-1 ring-gray-200',
  student:      'bg-blue-100 text-blue-700 ring-1 ring-blue-200',
  employee:     'bg-purple-100 text-purple-700 ring-1 ring-purple-200',
  pending:      'bg-yellow-100 text-yellow-700 ring-1 ring-yellow-200',
  acknowledged: 'bg-gray-100 text-gray-500 ring-1 ring-gray-200',
}

export default function Badge({ value }: { value: string }) {
  const cls = styles[value] ?? 'bg-gray-100 text-gray-600 ring-1 ring-gray-200'
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium capitalize ${cls}`}>
      {value}
    </span>
  )
}
