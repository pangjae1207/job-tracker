import { useState, useEffect, useRef } from 'react'
import { SaveIcon, UploadIcon, PlusIcon, XIcon } from 'lucide-react'
import { settings as settingsApi } from '../api/client'

function Section({ title, children }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-6 space-y-4">
      <h2 className="font-bold text-gray-800">{title}</h2>
      {children}
    </div>
  )
}

function Field({ label, description, children }) {
  return (
    <div className="flex items-start justify-between gap-4">
      <div>
        <p className="text-sm font-medium text-gray-700">{label}</p>
        {description && <p className="text-xs text-gray-400 mt-0.5">{description}</p>}
      </div>
      <div className="shrink-0">{children}</div>
    </div>
  )
}

export default function SettingsPage() {
  const [form, setForm] = useState({
    portfolio_text: '',
    portfolio_filename: '',
    fit_score_threshold: 60,
    max_daily_notifications: 10,
    crawl_mode: 'all',
    filter_keywords: [],
    notification_channel: 'email',
  })
  const [newKeyword, setNewKeyword] = useState('')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [uploading, setUploading] = useState(false)
  const fileRef = useRef()

  useEffect(() => {
    settingsApi.get().then(r => {
      if (r.data) setForm(prev => ({ ...prev, ...r.data }))
    })
  }, [])

  function set(key, value) {
    setForm(prev => ({ ...prev, [key]: value }))
  }

  async function handleSave() {
    setSaving(true)
    try {
      await settingsApi.update({
        portfolio_text: form.portfolio_text,
        fit_score_threshold: Number(form.fit_score_threshold),
        max_daily_notifications: Number(form.max_daily_notifications),
        crawl_mode: form.crawl_mode,
        filter_keywords: form.filter_keywords,
        notification_channel: form.notification_channel,
      })
      setSaved(true)
      setTimeout(() => setSaved(false), 2000)
    } finally {
      setSaving(false)
    }
  }

  async function handleFileUpload(e) {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true)
    try {
      const res = await settingsApi.uploadPortfolio(file)
      alert(`업로드 완료: ${res.data.filename} (${res.data.chars.toLocaleString()}자)`)
      settingsApi.get().then(r => setForm(prev => ({ ...prev, ...r.data })))
    } catch (err) {
      alert('업로드 실패: ' + (err.response?.data?.detail || err.message))
    } finally {
      setUploading(false)
      e.target.value = ''
    }
  }

  function addKeyword() {
    const kw = newKeyword.trim()
    if (!kw || form.filter_keywords.includes(kw)) return
    set('filter_keywords', [...form.filter_keywords, kw])
    setNewKeyword('')
  }

  function removeKeyword(kw) {
    set('filter_keywords', form.filter_keywords.filter(k => k !== kw))
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">설정</h1>

      {/* 포트폴리오 */}
      <Section title="포트폴리오">
        <Field label="PDF 업로드" description="PDF에서 텍스트를 자동 추출합니다">
          <div>
            <button
              onClick={() => fileRef.current.click()}
              disabled={uploading}
              className="flex items-center gap-2 text-sm bg-gray-100 hover:bg-gray-200 px-3 py-1.5 rounded-lg"
            >
              <UploadIcon size={14} />
              {uploading ? '업로드 중...' : 'PDF 선택'}
            </button>
            {form.portfolio_filename && (
              <p className="text-xs text-gray-400 mt-1">{form.portfolio_filename}</p>
            )}
            <input ref={fileRef} type="file" accept=".pdf" className="hidden" onChange={handleFileUpload} />
          </div>
        </Field>

        <div>
          <p className="text-sm font-medium text-gray-700 mb-2">또는 직접 입력</p>
          <textarea
            value={form.portfolio_text || ''}
            onChange={(e) => set('portfolio_text', e.target.value)}
            placeholder="포트폴리오 내용을 텍스트로 입력하세요..."
            rows={6}
            className="w-full text-sm border border-gray-200 rounded-lg p-3 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
          />
          <p className="text-xs text-gray-400 mt-1">{(form.portfolio_text || '').length}자</p>
        </div>
      </Section>

      {/* 알림 설정 */}
      <Section title="알림 설정">
        <Field label="알림 채널">
          <select
            value={form.notification_channel}
            onChange={(e) => set('notification_channel', e.target.value)}
            className="text-sm border border-gray-200 rounded-lg px-3 py-1.5"
          >
            <option value="email">이메일</option>
            <option value="kakao">카카오톡</option>
            <option value="both">둘 다</option>
          </select>
        </Field>

        <Field label="알림 점수 기준" description="이 점수 이상인 공고만 알림 발송">
          <div className="flex items-center gap-2">
            <input
              type="number"
              min={0} max={100}
              value={form.fit_score_threshold}
              onChange={(e) => set('fit_score_threshold', e.target.value)}
              className="w-20 text-sm border border-gray-200 rounded-lg px-3 py-1.5 text-center"
            />
            <span className="text-sm text-gray-500">점</span>
          </div>
        </Field>

        <Field label="하루 최대 알림 수">
          <div className="flex items-center gap-2">
            <input
              type="number"
              min={1} max={100}
              value={form.max_daily_notifications}
              onChange={(e) => set('max_daily_notifications', e.target.value)}
              className="w-20 text-sm border border-gray-200 rounded-lg px-3 py-1.5 text-center"
            />
            <span className="text-sm text-gray-500">개</span>
          </div>
        </Field>
      </Section>

      {/* 크롤링 모드 */}
      <Section title="크롤링 설정">
        <Field label="크롤링 모드">
          <select
            value={form.crawl_mode}
            onChange={(e) => set('crawl_mode', e.target.value)}
            className="text-sm border border-gray-200 rounded-lg px-3 py-1.5"
          >
            <option value="all">전체 모드 (모든 공고 수집)</option>
            <option value="filter">필터 모드 (키워드 매칭)</option>
          </select>
        </Field>

        {form.crawl_mode === 'filter' && (
          <div>
            <p className="text-sm font-medium text-gray-700 mb-2">관심 키워드</p>
            <div className="flex flex-wrap gap-2 mb-2">
              {form.filter_keywords.map(kw => (
                <span key={kw} className="flex items-center gap-1 bg-blue-50 text-blue-700 text-xs px-2 py-1 rounded-full">
                  {kw}
                  <button onClick={() => removeKeyword(kw)} className="hover:text-red-500">
                    <XIcon size={12} />
                  </button>
                </span>
              ))}
            </div>
            <div className="flex gap-2">
              <input
                type="text"
                value={newKeyword}
                onChange={(e) => setNewKeyword(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && addKeyword()}
                placeholder="키워드 입력 후 Enter"
                className="flex-1 text-sm border border-gray-200 rounded-lg px-3 py-1.5"
              />
              <button
                onClick={addKeyword}
                className="p-1.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                <PlusIcon size={16} />
              </button>
            </div>
          </div>
        )}
      </Section>

      {/* 저장 버튼 */}
      <button
        onClick={handleSave}
        disabled={saving}
        className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white px-6 py-2.5 rounded-lg font-medium transition-colors"
      >
        <SaveIcon size={16} />
        {saved ? '저장됨!' : saving ? '저장 중...' : '설정 저장'}
      </button>
    </div>
  )
}
