import { useState, useEffect } from 'react'
import dayjs from 'dayjs'
import { ChevronLeftIcon, ChevronRightIcon, ExternalLinkIcon, Trash2Icon } from 'lucide-react'
import ScoreBadge from '../components/ScoreBadge'
import { calendar as calendarApi } from '../api/client'

function MiniCalendar({ year, month, jobsByDate, selectedDate, onSelectDate }) {
  const firstDay = dayjs(`${year}-${month}-01`)
  const daysInMonth = firstDay.daysInMonth()
  const startDow = firstDay.day()

  const cells = []
  for (let i = 0; i < startDow; i++) cells.push(null)
  for (let d = 1; d <= daysInMonth; d++) cells.push(d)

  const today = dayjs()

  return (
    <div className="grid grid-cols-7 gap-1 text-center text-xs">
      {['일', '월', '화', '수', '목', '금', '토'].map(d => (
        <div key={d} className="font-medium text-gray-400 py-1">{d}</div>
      ))}
      {cells.map((day, i) => {
        if (!day) return <div key={i} />
        const dateStr = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
        const hasJob = jobsByDate[dateStr]?.length > 0
        const isToday = today.format('YYYY-MM-DD') === dateStr
        const isSelected = selectedDate === dateStr

        return (
          <button
            key={i}
            onClick={() => onSelectDate(isSelected ? null : dateStr)}
            className={`relative py-1.5 rounded-lg font-medium transition-colors
              ${isSelected ? 'bg-blue-600 text-white' : isToday ? 'bg-blue-50 text-blue-700' : 'text-gray-700 hover:bg-gray-100'}
            `}
          >
            {day}
            {hasJob && (
              <span className={`absolute bottom-0.5 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full ${isSelected ? 'bg-white' : 'bg-blue-500'}`} />
            )}
          </button>
        )
      })}
    </div>
  )
}

export default function CalendarPage() {
  const [data, setData] = useState({ with_deadline: [], no_deadline: [] })
  const [year, setYear] = useState(dayjs().year())
  const [month, setMonth] = useState(dayjs().month() + 1)
  const [selectedDate, setSelectedDate] = useState(null)
  const [memos, setMemos] = useState({})

  useEffect(() => {
    calendarApi.list().then(r => {
      setData(r.data)
      const m = {}
      r.data.with_deadline.forEach(j => { m[j.id] = j.memo || '' })
      r.data.no_deadline.forEach(j => { m[j.id] = j.memo || '' })
      setMemos(m)
    })
  }, [])

  // 날짜별 공고 그룹
  const jobsByDate = {}
  data.with_deadline.forEach(job => {
    if (job.deadline) {
      const d = job.deadline.replace(/\./g, '-').slice(0, 10)
      if (!jobsByDate[d]) jobsByDate[d] = []
      jobsByDate[d].push(job)
    }
  })

  const displayedJobs = selectedDate
    ? (jobsByDate[selectedDate] || [])
    : data.with_deadline

  async function handleRemove(jobId) {
    await calendarApi.remove(jobId)
    setData(prev => ({
      with_deadline: prev.with_deadline.filter(j => j.id !== jobId),
      no_deadline: prev.no_deadline.filter(j => j.id !== jobId),
    }))
  }

  async function handleMemoSave(jobId) {
    await calendarApi.updateMemo(jobId, memos[jobId] || '')
  }

  function prevMonth() {
    if (month === 1) { setYear(y => y - 1); setMonth(12) }
    else setMonth(m => m - 1)
    setSelectedDate(null)
  }

  function nextMonth() {
    if (month === 12) { setYear(y => y + 1); setMonth(1) }
    else setMonth(m => m + 1)
    setSelectedDate(null)
  }

  return (
    <div className="flex gap-6">
      {/* 캘린더 사이드바 */}
      <div className="w-72 shrink-0">
        <div className="bg-white rounded-xl border border-gray-200 p-4">
          <div className="flex items-center justify-between mb-4">
            <button onClick={prevMonth} className="p-1 rounded hover:bg-gray-100">
              <ChevronLeftIcon size={18} />
            </button>
            <span className="font-semibold">{year}년 {month}월</span>
            <button onClick={nextMonth} className="p-1 rounded hover:bg-gray-100">
              <ChevronRightIcon size={18} />
            </button>
          </div>
          <MiniCalendar
            year={year} month={month}
            jobsByDate={jobsByDate}
            selectedDate={selectedDate}
            onSelectDate={setSelectedDate}
          />
        </div>

        {/* 상시채용 목록 */}
        {data.no_deadline.length > 0 && (
          <div className="bg-white rounded-xl border border-gray-200 p-4 mt-4">
            <h3 className="font-semibold text-sm text-gray-700 mb-3">
              상시채용 ({data.no_deadline.length})
            </h3>
            <div className="space-y-2">
              {data.no_deadline.map(job => (
                <div key={job.id} className="text-xs">
                  <div className="flex items-center justify-between gap-1">
                    <a href={job.url} target="_blank" rel="noreferrer"
                      className="text-gray-700 hover:text-blue-600 font-medium truncate">
                      {job.title}
                    </a>
                    <button onClick={() => handleRemove(job.id)} className="text-gray-300 hover:text-red-400 shrink-0">
                      <Trash2Icon size={13} />
                    </button>
                  </div>
                  <p className="text-gray-400">{job.company}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 공고 목록 */}
      <div className="flex-1">
        <h2 className="text-lg font-bold text-gray-900 mb-4">
          {selectedDate ? `${selectedDate} 마감 공고` : '캘린더 공고 전체'}
          <span className="text-sm font-normal text-gray-500 ml-2">({displayedJobs.length}개)</span>
        </h2>

        {displayedJobs.length === 0 ? (
          <div className="text-center py-20 text-gray-400">
            {selectedDate ? '해당 날짜에 공고가 없습니다' : '캘린더에 추가된 공고가 없습니다'}
          </div>
        ) : (
          <div className="space-y-3">
            {displayedJobs.map(job => (
              <div key={job.id} className="bg-white rounded-xl border border-gray-200 p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <ScoreBadge score={job.score} />
                      <span className="text-xs text-gray-400">마감: {job.deadline || '상시'}</span>
                    </div>
                    <h3 className="font-semibold truncate">{job.title}</h3>
                    <p className="text-sm text-gray-500">{job.company}</p>
                  </div>
                  <div className="flex gap-1 shrink-0">
                    <a href={job.url} target="_blank" rel="noreferrer"
                      className="p-1.5 rounded-lg text-gray-400 hover:text-blue-500 hover:bg-blue-50">
                      <ExternalLinkIcon size={15} />
                    </a>
                    <button onClick={() => handleRemove(job.id)}
                      className="p-1.5 rounded-lg text-gray-400 hover:text-red-500 hover:bg-red-50">
                      <Trash2Icon size={15} />
                    </button>
                  </div>
                </div>

                <div className="mt-3">
                  <textarea
                    value={memos[job.id] || ''}
                    onChange={(e) => setMemos(prev => ({ ...prev, [job.id]: e.target.value }))}
                    onBlur={() => handleMemoSave(job.id)}
                    placeholder="메모를 입력하세요..."
                    rows={2}
                    className="w-full text-sm border border-gray-200 rounded-lg p-2 resize-none focus:outline-none focus:ring-2 focus:ring-blue-500 text-gray-700 placeholder-gray-300"
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
