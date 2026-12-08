const colors: Record<string, string> = {
  authorized: 'bg-green-100 text-green-700',
  forbidden:  'bg-red-100 text-red-700',
  unknown:    'bg-yellow-100 text-yellow-700',
  active:     'bg-green-100 text-green-700',
  suspended:  'bg-red-100 text-red-700',
  online:     'bg-green-100 text-green-700',
  offline:    'bg-gray-100 text-gray-500',
}

export default function Badge({ value }: { value: string }) {
  const cls = colors[value] ?? 'bg-gray-100 text-gray-600'
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-medium capitalize ${cls}`}>
      {value}
    </span>
  )
}
