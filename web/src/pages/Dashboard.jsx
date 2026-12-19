import { useState, useEffect, useCallback } from 'react'
import { RefreshCwIcon, SearchIcon } from 'lucide-react'
import JobCard from '../components/JobCard'
import { jobs as jobsApi, crawl as crawlApi } from '../api/client'

const SORT_OPTIONS = [
  { value: 'score',        label: '점수순' },
  { value: 'deadline',     label: '마감임박순' },
  { value: 'company',      label: '회사명순' },
  { value: 'collected_at', label: '최신순' },
]

const CATEGORIES = [
  { value: '',      label: '전체' },
  { value: '채용공고', label: '💼 채용공고' },
  { value: '인턴',    label: '🎓 인턴' },
  { value: '교육',    label: '📚 교육' },
  { value: '공모전',  label: '🏆 공모전' },
  { value: '대외활동', label: '🌐 대외활동' },
]

export default function Dashboard() {
  const [allJobs, setAllJobs]       = useState([])   // 전체 (카운트용)
  const [total, setTotal]           = useState(0)
  const [loading, setLoading]       = useState(true)
  const [crawling, setCrawling]     = useState(false)
  const [sort, setSort]             = useState('score')
  const [search, setSearch]         = useState('')
  const [minScore, setMinScore]     = useState('')
  const [statusFilter, setStatus]   = useState('')
  const [category, setCategory]     = useState('')

  // 카테고리 필터 적용한 표시용 목록
  const jobList = category
    ? allJobs.filter(j => j.department === category)
    : allJobs

  const fetchJobs = useCallback(async () => {
    setLoading(true)
    try {
      const params = { sort, limit: 200 }
      if (search)       params.search    = search
      if (minScore)     params.min_score = minScore
      if (statusFilter) params.status    = statusFilter
      const res = await jobsApi.list(params)
      setAllJobs(res.data.jobs)
      setTotal(res.data.total)
    } finally {
      setLoading(false)
    }
  }, [sort, search, minScore, statusFilter])

  useEffect(() => { fetchJobs() }, [fetchJobs])

  async function handleCrawl() {
    if (crawling) return
    setCrawling(true)
    try {
      await crawlApi.trigger()
      setTimeout(fetchJobs, 5000)
    } catch {
      alert('크롤링 시작 실패')
    } finally {
      setTimeout(() => setCrawling(false), 3000)
    }
  }

  function handleStatusChange(jobId, status) {
    setAllJobs(prev => prev.map(j => j.id === jobId ? { ...j, status } : j))
  }

  return (
    <div>
      {/* 헤더 */}
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">채용 공고</h1>
          <p className="text-sm text-gray-500 mt-0.5">총 {total}개 수집</p>
        </div>
        <button
          onClick={handleCrawl}
          disabled={crawling}
          className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
        >
          <RefreshCwIcon size={16} className={crawling ? 'animate-spin' : ''} />
          {crawling ? '수집 중...' : '지금 수집'}
        </button>
      </div>

      {/* 카테고리 탭 */}
      <div className="flex gap-1 mb-4 overflow-x-auto pb-1">
        {CATEGORIES.map(cat => (
          <button
            key={cat.value}
            onClick={() => setCategory(cat.value)}
            className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors
              ${category === cat.value
                ? 'bg-blue-600 text-white'
                : 'bg-white text-gray-600 border border-gray-200 hover:bg-gray-50'}`}
          >
            {cat.label}
            {cat.value !== '' && (
              <span className={`ml-1.5 text-xs px-1.5 py-0.5 rounded-full
                ${category === cat.value ? 'bg-blue-500 text-white' : 'bg-gray-100 text-gray-500'}`}>
                {allJobs.filter(j => j.department === cat.value).length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* 필터 */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 mb-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-48">
          <SearchIcon size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            type="text"
            placeholder="회사명, 직무 검색"
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <select
          value={sort}
          onChange={e => setSort(e.target.value)}
          className="text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          {SORT_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        <select
          value={statusFilter}
          onChange={e => setStatus(e.target.value)}
          className="text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">전체 상태</option>
          <option value="saved">관심</option>
          <option value="applied">지원</option>
          <option value="doc_pass">서류합격</option>
          <option value="interview">면접</option>
          <option value="final">최종합격</option>
          <option value="rejected">불합격</option>
        </select>

        <input
          type="number"
          placeholder="최소 점수"
          value={minScore}
          onChange={e => setMinScore(e.target.value)}
          className="w-24 text-sm border border-gray-200 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* 공고 목록 */}
      {loading ? (
        <div className="text-center py-20 text-gray-400">불러오는 중...</div>
      ) : jobList.length === 0 ? (
        <div className="text-center py-20 text-gray-400">
          <p className="text-lg font-medium">공고가 없습니다</p>
          <p className="text-sm mt-1">위 버튼으로 공고를 수집해보세요</p>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-1 lg:grid-cols-2">
          {jobList.map(job => (
            <JobCard
              key={job.id}
              job={job}
              onStatusChange={handleStatusChange}
              onCalendarChange={fetchJobs}
            />
          ))}
        </div>
      )}
    </div>
  )
}
