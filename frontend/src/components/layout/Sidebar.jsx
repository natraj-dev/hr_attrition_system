import { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { useTheme } from '../../context/ThemeContext'
import {
  LayoutDashboard, Users, Building2, Brain, BarChart3, AlertTriangle,
  FileText, Bell, Settings, LogOut, ChevronLeft, ChevronRight,
  Sun, Moon, Shield, Sparkles, TrendingUp, Database, UserCog,
} from 'lucide-react'
import clsx from 'clsx'

const NAV_ITEMS = [
  { label: 'Dashboard', icon: LayoutDashboard, to: '/dashboard', roles: ['admin','hr_manager','hr_analyst','department_manager','viewer'] },
  { label: 'Employees', icon: Users, to: '/employees', roles: ['admin','hr_manager','hr_analyst','department_manager'] },
  { label: 'Departments', icon: Building2, to: '/departments', roles: ['admin','hr_manager','hr_analyst'] },
  { label: 'Predictions', icon: Brain, to: '/predictions', roles: ['admin','hr_manager','hr_analyst'] },
  { label: 'Risk Dashboard', icon: AlertTriangle, to: '/risk', roles: ['admin','hr_manager','hr_analyst','department_manager'] },
  { label: 'Analytics', icon: BarChart3, to: '/analytics', roles: ['admin','hr_manager','hr_analyst'] },
  { label: 'ML Models', icon: TrendingUp, to: '/ml', roles: ['admin','hr_manager','hr_analyst'] },
  { label: 'AI Insights', icon: Sparkles, to: '/ai', roles: ['admin','hr_manager','hr_analyst','department_manager'] },
  { label: 'Reports', icon: FileText, to: '/reports', roles: ['admin','hr_manager','hr_analyst','department_manager','viewer'] },
  { label: 'Notifications', icon: Bell, to: '/notifications', roles: ['admin','hr_manager','hr_analyst','department_manager','viewer'] },
  { label: 'Admin Panel', icon: Shield, to: '/admin', roles: ['admin'] },
  { label: 'Settings', icon: Settings, to: '/settings', roles: ['admin','hr_manager','hr_analyst','department_manager','viewer'] },
]

const ROLE_BADGES = {
  admin: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-400',
  hr_manager: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-400',
  hr_analyst: 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/30 dark:text-cyan-400',
  department_manager: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400',
  viewer: 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300',
}

export default function Sidebar({ notifications = 0 }) {
  const [collapsed, setCollapsed] = useState(false)
  const { user, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const filtered = NAV_ITEMS.filter((item) => item.roles.includes(user?.role))

  return (
    <aside className={clsx(
      'fixed top-0 left-0 h-full z-30 flex flex-col transition-all duration-300',
      'bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-800',
      collapsed ? 'w-16' : 'w-64',
    )}>
      {/* Logo */}
      <div className="flex items-center justify-between p-4 border-b border-gray-200 dark:border-gray-800">
        {!collapsed && (
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <div>
              <p className="font-bold text-sm text-gray-900 dark:text-white leading-tight">HR Attrition</p>
              <p className="text-xs text-gray-500 dark:text-gray-400">AI System</p>
            </div>
          </div>
        )}
        {collapsed && (
          <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center mx-auto">
            <Brain className="w-5 h-5 text-white" />
          </div>
        )}
        <button onClick={() => setCollapsed(!collapsed)}
          className="p-1 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-500 dark:text-gray-400">
          {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1">
        {filtered.map((item) => (
          <NavLink key={item.to} to={item.to}
            className={({ isActive }) => clsx('sidebar-link', isActive && 'active', collapsed && 'justify-center')}>
            <div className="relative flex-shrink-0">
              <item.icon className="w-5 h-5" />
              {item.to === '/notifications' && notifications > 0 && (
                <span className="absolute -top-1.5 -right-1.5 w-4 h-4 bg-red-500 text-white text-xs rounded-full flex items-center justify-center">
                  {notifications > 9 ? '9+' : notifications}
                </span>
              )}
            </div>
            {!collapsed && <span>{item.label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* User section */}
      <div className="border-t border-gray-200 dark:border-gray-800 p-3 space-y-2">
        <button onClick={toggle}
          className={clsx('w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm',
            'text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors',
            collapsed && 'justify-center')}>
          {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          {!collapsed && <span>{dark ? 'Light Mode' : 'Dark Mode'}</span>}
        </button>

        {!collapsed && (
          <div className="px-3 py-2 rounded-lg bg-gray-50 dark:bg-gray-800">
            <p className="text-sm font-medium text-gray-900 dark:text-white truncate">{user?.full_name}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400 truncate">{user?.email}</p>
            <span className={clsx('mt-1 inline-block text-xs px-2 py-0.5 rounded-full font-medium', ROLE_BADGES[user?.role])}>
              {user?.role?.replace(/_/g, ' ')}
            </span>
          </div>
        )}

        <button onClick={handleLogout}
          className={clsx('w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm',
            'text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 transition-colors',
            collapsed && 'justify-center')}>
          <LogOut className="w-4 h-4" />
          {!collapsed && <span>Logout</span>}
        </button>
      </div>
    </aside>
  )
}
