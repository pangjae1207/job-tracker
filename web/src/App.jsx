import { Routes, Route, NavLink } from 'react-router-dom'
import { BriefcaseIcon, CalendarIcon, BellIcon, SettingsIcon } from 'lucide-react'
import Dashboard from './pages/Dashboard'
import CalendarPage from './pages/CalendarPage'
import NotificationsPage from './pages/NotificationsPage'
import SettingsPage from './pages/SettingsPage'
import { useUnreadCount } from './hooks/useNotifications'

function NavItem({ to, icon: Icon, label, badge }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors relative
        ${isActive ? 'bg-blue-50 text-blue-700' : 'text-gray-600 hover:bg-gray-100'}`
      }
    >
      <Icon size={18} />
      {label}
      {badge > 0 && (
        <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
          {badge > 99 ? '99+' : badge}
        </span>
      )}
    </NavLink>
  )
}

export default function App() {
  const unreadCount = useUnreadCount()

  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between">
          <button onClick={() => window.location.reload()} className="font-bold text-lg text-blue-700 hover:text-blue-500 transition-colors">채용 트래커</button>
          <nav className="flex items-center gap-1">
            <NavItem to="/" icon={BriefcaseIcon} label="대시보드" />
            <NavItem to="/calendar" icon={CalendarIcon} label="캘린더" />
            <NavItem to="/notifications" icon={BellIcon} label="알림" badge={unreadCount} />
            <NavItem to="/settings" icon={SettingsIcon} label="설정" />
          </nav>
        </div>
      </header>

      <main className="flex-1 max-w-7xl mx-auto w-full px-4 py-6">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/calendar" element={<CalendarPage />} />
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </main>
    </div>
  )
}
