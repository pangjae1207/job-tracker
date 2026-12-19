import { useState, useEffect } from 'react'
import { BellOffIcon, ExternalLinkIcon } from 'lucide-react'
import dayjs from 'dayjs'
import ScoreBadge from '../components/ScoreBadge'
import { notifications as notifApi } from '../api/client'

export default function NotificationsPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    notifApi.list()
      .then(r => setItems(r.data))
      .finally(() => setLoading(false))
  }, [])

  async function handleRead(id) {
    await notifApi.markRead(id)
    setItems(prev => prev.map(n => n.id === id ? { ...n, is_read: 1 } : n))
  }

  async function handleReadAll() {
    const unread = items.filter(n => !n.is_read)
    await Promise.all(unread.map(n => notifApi.markRead(n.id)))
    setItems(prev => prev.map(n => ({ ...n, is_read: 1 })))
  }

  const unreadCount = items.filter(n => !n.is_read).length

  if (loading) return <div className="text-center py-20 text-gray-400">불러오는 중...</div>

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">알림</h1>
          {unreadCount > 0 && (
            <p className="text-sm text-blue-600 mt-0.5">읽지 않은 알림 {unreadCount}개</p>
          )}
        </div>
        {unreadCount > 0 && (
          <button
            onClick={handleReadAll}
            className="text-sm text-gray-500 hover:text-gray-700 underline"
          >
            모두 읽음 처리
          </button>
        )}
      </div>

      {items.length === 0 ? (
        <div className="text-center py-20 text-gray-400">
          <BellOffIcon size={40} className="mx-auto mb-3 opacity-40" />
          <p className="font-medium">알림이 없습니다</p>
        </div>
      ) : (
        <div className="space-y-2">
          {items.map(n => (
            <div
              key={n.id}
              onClick={() => !n.is_read && handleRead(n.id)}
              className={`bg-white rounded-xl border p-4 flex items-center gap-4 cursor-pointer transition-all
                ${n.is_read ? 'border-gray-200 opacity-70' : 'border-blue-200 shadow-sm hover:shadow-md'}`}
            >
              {!n.is_read && (
                <span className="w-2 h-2 rounded-full bg-blue-500 shrink-0" />
              )}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-0.5">
                  <ScoreBadge score={n.score} />
                  <span className="text-xs text-gray-400">
                    {dayjs(n.sent_at).format('MM.DD HH:mm')}
                  </span>
                </div>
                <p className="font-semibold text-gray-900 truncate">{n.title}</p>
                <p className="text-sm text-gray-500">{n.company}</p>
              </div>
              <a
                href={n.url}
                target="_blank"
                rel="noreferrer"
                onClick={(e) => e.stopPropagation()}
                className="p-2 rounded-lg text-gray-400 hover:text-blue-500 hover:bg-blue-50 shrink-0"
              >
                <ExternalLinkIcon size={16} />
              </a>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
