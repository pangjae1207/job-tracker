import { useState, useEffect } from 'react'
import { notifications } from '../api/client'

export function useUnreadCount() {
  const [count, setCount] = useState(0)

  useEffect(() => {
    const fetch = () =>
      notifications.unreadCount().then(r => setCount(r.data.count)).catch(() => {})
    fetch()
    const id = setInterval(fetch, 30000)
    return () => clearInterval(id)
  }, [])

  return count
}
