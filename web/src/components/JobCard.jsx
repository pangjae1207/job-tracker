import { useState } from 'react'
import { ExternalLinkIcon, CalendarPlusIcon, ChevronDownIcon, ChevronUpIcon } from 'lucide-react'
import dayjs from 'dayjs'
import ScoreBadge from './ScoreBadge'
import StatusSelect from './StatusSelect'
import { jobs as jobsApi, calendar } from '../api/client'

export default function JobCard({ job, onStatusChange, onCalendarChange }) {
  const [expanded, setExpanded] = useState(false)
  const [inCalendar, setInCalendar] = useState(job.in_calendar)

  const SPECIAL = ['상시모집', '선착순', '채용시마감']
  const isSpecial = job.deadline && SPECIAL.includes(job.deadline)
  const isDateDeadline = job.deadline && /^\d{4}/.test(job.deadline)

  const deadlineLabel = isSpecial
    ? job.deadline
    : isDateDeadline
      ? dayjs(job.deadline).format('MM.DD')
      : '미정'

  const daysLeft = isDateDeadline
    ? dayjs(job.deadline).diff(dayjs(), 'day')
    : null

  const isUrgent = daysLeft !== null && daysLeft <= 7

  const deadlineStyle = isSpecial
    ? { '상시모집': 'text-green-600', '선착순': 'text-orange-500', '채용시마감': 'text-purple-600' }[job.deadline] || 'text-gray-500'
    : isUrgent ? 'text-red-600 font-semibold' : 'text-gray-500'

  async function handleStatusChange(status) {
    await jobsApi.updateStatus(job.id, status)
    onStatusChange?.(job.id, status)
  }

  async function handleCalendarToggle() {
    if (inCalendar) {
      await calendar.remove(job.id)
      setInCalendar(false)
    } else {
      await calendar.add(job.id)
      setInCalendar(true)
    }
    onCalendarChange?.()
  }

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <ScoreBadge score={job.score} />
            {job.department && (
              <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full">
                {job.department}
              </span>
            )}
            {isSpecial && (
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium
                ${{ '상시모집': 'bg-green-50 text-green-700', '선착순': 'bg-orange-50 text-orange-700', '채용시마감': 'bg-purple-50 text-purple-700' }[job.deadline] || ''}`}>
                {job.deadline}
              </span>
            )}
            {isUrgent && (
              <span className="text-xs bg-red-50 text-red-600 px-2 py-0.5 rounded-full font-medium">
                마감임박
              </span>
            )}
          </div>
          <h3 className="mt-1 font-semibold text-gray-900 truncate">{job.title}</h3>
          <p className="text-sm text-gray-500">
            {job.company}
            {job.department && <span className="ml-2 text-gray-400">· {job.department}</span>}
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span className={`text-xs ${deadlineStyle}`}>
            {deadlineLabel}
            {isUrgent && daysLeft === 0 && ' (오늘마감)'}
            {isUrgent && daysLeft > 0 && ` (D-${daysLeft})`}
          </span>
          <StatusSelect value={job.status} onChange={handleStatusChange} />
          <button
            onClick={handleCalendarToggle}
            title={inCalendar ? '캘린더에서 제거' : '캘린더에 추가'}
            className={`p-1.5 rounded-lg transition-colors ${
              inCalendar ? 'text-blue-600 bg-blue-50' : 'text-gray-400 hover:text-blue-500 hover:bg-blue-50'
            }`}
          >
            <CalendarPlusIcon size={16} />
          </button>
          <a
            href={job.url}
            target="_blank"
            rel="noreferrer"
            className="p-1.5 rounded-lg text-gray-400 hover:text-blue-500 hover:bg-blue-50 transition-colors"
          >
            <ExternalLinkIcon size={16} />
          </a>
        </div>
      </div>

      {job.summary && (
        <>
          <button
            onClick={() => setExpanded(!expanded)}
            className="mt-3 flex items-center gap-1 text-xs text-blue-600 hover:text-blue-800"
          >
            {expanded ? <ChevronUpIcon size={14} /> : <ChevronDownIcon size={14} />}
            AI 분석 {expanded ? '접기' : '보기'}
          </button>

          {expanded && (
            <div className="mt-2 space-y-2 text-sm">
              <p className="text-gray-700 bg-gray-50 rounded-lg p-3">{job.summary}</p>
              {job.strengths?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-green-700 mb-1">강점</p>
                  <ul className="space-y-0.5">
                    {job.strengths.map((s, i) => (
                      <li key={i} className="text-xs text-gray-600 flex gap-1">
                        <span className="text-green-500">✓</span> {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {job.gaps?.length > 0 && (
                <div>
                  <p className="text-xs font-semibold text-orange-700 mb-1">보완 필요</p>
                  <ul className="space-y-0.5">
                    {job.gaps.map((g, i) => (
                      <li key={i} className="text-xs text-gray-600 flex gap-1">
                        <span className="text-orange-400">△</span> {g}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </>
      )}
    </div>
  )
}
