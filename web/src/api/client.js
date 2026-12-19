import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

export const jobs = {
  list: (params) => api.get('/jobs', { params }),
  get: (id) => api.get(`/jobs/${id}`),
  updateStatus: (id, status) => api.patch(`/jobs/${id}/status`, { status }),
}

export const calendar = {
  list: () => api.get('/calendar'),
  add: (jobId, memo = '') => api.post(`/calendar/${jobId}`, { memo }),
  remove: (jobId) => api.delete(`/calendar/${jobId}`),
  updateMemo: (jobId, memo) => api.patch(`/calendar/${jobId}/memo`, { memo }),
}

export const notifications = {
  list: () => api.get('/notifications'),
  markRead: (id) => api.patch(`/notifications/${id}/read`),
  unreadCount: () => api.get('/notifications/unread-count'),
}

export const settings = {
  get: () => api.get('/settings'),
  update: (data) => api.patch('/settings', data),
  uploadPortfolio: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post('/settings/portfolio/upload', fd)
  },
}

export const crawl = {
  trigger: () => api.post('/crawl'),
  status: () => api.get('/crawl/status'),
}

export default api
