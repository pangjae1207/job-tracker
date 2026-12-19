const STATUS_OPTIONS = [
  { value: 'saved', label: '관심' },
  { value: 'applied', label: '지원' },
  { value: 'doc_pass', label: '서류합격' },
  { value: 'interview', label: '면접' },
  { value: 'final', label: '최종합격' },
  { value: 'rejected', label: '불합격' },
]

const STATUS_COLORS = {
  saved: 'bg-gray-100 text-gray-700',
  applied: 'bg-blue-100 text-blue-700',
  doc_pass: 'bg-purple-100 text-purple-700',
  interview: 'bg-orange-100 text-orange-700',
  final: 'bg-green-100 text-green-700',
  rejected: 'bg-red-100 text-red-700',
}

export default function StatusSelect({ value, onChange }) {
  return (
    <select
      value={value || 'saved'}
      onChange={(e) => onChange(e.target.value)}
      className={`text-xs font-medium px-2 py-1 rounded-full border-0 cursor-pointer focus:ring-1 focus:ring-blue-500 ${STATUS_COLORS[value || 'saved']}`}
    >
      {STATUS_OPTIONS.map((o) => (
        <option key={o.value} value={o.value}>{o.label}</option>
      ))}
    </select>
  )
}

export { STATUS_OPTIONS, STATUS_COLORS }
