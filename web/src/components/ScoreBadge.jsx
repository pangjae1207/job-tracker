export default function ScoreBadge({ score }) {
  if (score == null) return <span className="text-xs text-gray-400">미분석</span>

  const color =
    score >= 80 ? 'bg-green-100 text-green-800' :
    score >= 60 ? 'bg-blue-100 text-blue-800' :
    score >= 40 ? 'bg-yellow-100 text-yellow-800' :
    'bg-gray-100 text-gray-600'

  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-xs font-bold ${color}`}>
      {score}점
    </span>
  )
}
