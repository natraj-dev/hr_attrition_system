import { useState, useEffect } from 'react'
import { analyticsAPI, departmentsAPI, notificationsAPI, adminAPI, authAPI } from '../../api'
import { StatCard, LoadingSpinner, Alert, Modal, EmptyState, SearchInput, Pagination } from '../../components/common'
import { Line, Bar } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, BarElement, Filler, Title, Tooltip, Legend } from 'chart.js'
import { Building2, Bell, Settings as SettingsIcon, Shield, Plus, Trash2, Edit, Users, Check, RefreshCw, Loader2, Eye, Lock, Key, Monitor } from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import toast from 'react-hot-toast'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Filler, Title, Tooltip, Legend)

const chartOpts = {
  responsive: true, maintainAspectRatio: false,
  plugins: { legend: { labels: { color: '#9ca3af', font: { size: 11 } } } },
  scales: {
    x: { ticks: { color: '#9ca3af' }, grid: { color: '#1f2937' } },
    y: { ticks: { color: '#9ca3af' }, grid: { color: '#1f2937' } },
  },
}

// ─── Analytics Page ───────────────────────────────────────────────────────────
export function Analytics() {
  const [dash, setDash] = useState(null)
  const [trends, setTrends] = useState([])
  const [heatmap, setHeatmap] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([analyticsAPI.dashboard(), analyticsAPI.attritionTrends(12), analyticsAPI.satisfactionHeatmap()])
      .then(([d, t, h]) => { setDash(d.data); setTrends(t.data); setHeatmap(h.data) })
      .catch(() => toast.error('Failed to load analytics'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner text="Loading analytics..." />

  const trendChart = {
    labels: trends.map((t) => t.label),
    datasets: [
      { label: 'Attrition Count', data: trends.map((t) => t.attrition_count), borderColor: '#ef4444', backgroundColor: 'rgba(239,68,68,0.1)', fill: true, tension: 0.4 },
      { label: 'Total Employees', data: trends.map((t) => t.total_employees), borderColor: '#4f46e5', backgroundColor: 'rgba(79,70,229,0.05)', fill: true, tension: 0.4 },
    ],
  }

  const satMetrics = ['job_satisfaction', 'environment_satisfaction', 'relationship_satisfaction', 'work_life_balance', 'job_involvement']
  const satLabels = ['Job Sat.', 'Env. Sat.', 'Rel. Sat.', 'Work-Life', 'Involvement']

  const satChart = {
    labels: heatmap.map((d) => d.department),
    datasets: satMetrics.map((m, i) => ({
      label: satLabels[i],
      data: heatmap.map((d) => d[m]),
      borderColor: ['#4f46e5', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6'][i],
      backgroundColor: 'transparent', tension: 0.3,
    })),
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <h1 className="page-title">Analytics</h1>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Attrition Rate" value={`${dash?.attrition_rate?.toFixed(1) || 0}%`} color="red" />
        <StatCard title="Avg Risk Score" value={`${((dash?.avg_risk_score || 0) * 100).toFixed(1)}%`} color="yellow" />
        <StatCard title="High Risk" value={dash?.high_risk_employees || 0} color="red" />
        <StatCard title="Total Predictions" value={dash?.total_predictions?.toLocaleString() || 0} color="primary" />
      </div>
      <div className="card p-5">
        <h2 className="font-semibold text-gray-900 dark:text-white mb-4">12-Month Attrition Trend</h2>
        <div className="h-72"><Line data={trendChart} options={chartOpts} /></div>
      </div>
      {heatmap.length > 0 && (
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Satisfaction by Department</h2>
          <div className="h-72"><Line data={satChart} options={chartOpts} /></div>
        </div>
      )}
      {heatmap.length > 0 && (
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Satisfaction Heatmap</h2>
          <div className="table-wrapper">
            <table className="table">
              <thead>
                <tr><th>Department</th>{satLabels.map((l) => <th key={l}>{l}</th>)}</tr>
              </thead>
              <tbody>
                {heatmap.map((row) => (
                  <tr key={row.department}>
                    <td className="font-medium">{row.department}</td>
                    {satMetrics.map((m) => {
                      const v = row[m]; const pct = (v / 5) * 100
                      const color = v >= 4 ? 'bg-green-200 dark:bg-green-900/30' : v >= 3 ? 'bg-yellow-100 dark:bg-yellow-900/20' : 'bg-red-100 dark:bg-red-900/20'
                      return <td key={m} className={`text-center font-semibold ${color}`}>{v?.toFixed(1)}</td>
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

// ─── Departments Page ─────────────────────────────────────────────────────────
export function Departments() {
  const [depts, setDepts] = useState([])
  const [loading, setLoading] = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', code: '', description: '' })
  const [saving, setSaving] = useState(false)
  const { isAdmin } = useAuth()

  const load = async () => {
    setLoading(true)
    try { const { data } = await departmentsAPI.list(); setDepts(data) }
    catch { toast.error('Failed to load departments') }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  const save = async () => {
    setSaving(true)
    try {
      await departmentsAPI.create(form)
      toast.success('Department created')
      setShowForm(false); setForm({ name: '', code: '', description: '' }); load()
    } catch (e) { toast.error(e.message) }
    finally { setSaving(false) }
  }

  if (loading) return <LoadingSpinner />

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <h1 className="page-title">Departments</h1>
        {isAdmin() && <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2"><Plus className="w-4 h-4" /> Add Department</button>}
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {depts.map((d) => (
          <div key={d.id} className="card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 bg-primary-100 dark:bg-primary-900/30 rounded-xl flex items-center justify-center">
                  <Building2 className="w-5 h-5 text-primary-600" />
                </div>
                <div>
                  <h3 className="font-semibold text-gray-900 dark:text-white">{d.name}</h3>
                  <p className="text-xs text-gray-500 font-mono">{d.code}</p>
                </div>
              </div>
              <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${d.is_active ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400' : 'bg-gray-100 text-gray-500'}`}>
                {d.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            {d.description && <p className="text-sm text-gray-500 dark:text-gray-400">{d.description}</p>}
            <div className="grid grid-cols-3 gap-2 pt-2 border-t border-gray-100 dark:border-gray-800">
              <div className="text-center"><p className="text-xl font-bold text-gray-900 dark:text-white">{d.employee_count}</p><p className="text-xs text-gray-500">Employees</p></div>
              <div className="text-center"><p className={`text-xl font-bold ${d.attrition_rate > 15 ? 'text-red-600' : 'text-green-600'}`}>{d.attrition_rate?.toFixed(1)}%</p><p className="text-xs text-gray-500">Attrition</p></div>
              <div className="text-center"><p className="text-xl font-bold text-primary-600">{d.avg_satisfaction?.toFixed(1)}</p><p className="text-xs text-gray-500">Avg Sat.</p></div>
            </div>
          </div>
        ))}
      </div>
      <Modal open={showForm} onClose={() => setShowForm(false)} title="Add Department"
        footer={<div className="flex justify-end gap-3"><button onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
          <button onClick={save} disabled={saving} className="btn-primary">{saving ? 'Saving...' : 'Create'}</button></div>}>
        <div className="space-y-4">
          <div><label className="label">Department Name *</label><input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="input-field" /></div>
          <div><label className="label">Code *</label><input required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} className="input-field font-mono" placeholder="ENG" /></div>
          <div><label className="label">Description</label><textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} rows={2} className="input-field resize-none" /></div>
        </div>
      </Modal>
    </div>
  )
}

// ─── Notifications Page ───────────────────────────────────────────────────────
export function NotificationsPage() {
  const [data, setData] = useState({ items: [], total: 0, unread_count: 0, total_pages: 1 })
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [unreadOnly, setUnreadOnly] = useState(false)

  const load = async () => {
    setLoading(true)
    try { const { data: d } = await notificationsAPI.list({ page, page_size: 20, unread_only: unreadOnly }); setData(d) }
    catch { toast.error('Failed to load notifications') }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [page, unreadOnly])

  const markRead = async (id) => { await notificationsAPI.markRead(id); load() }
  const markAllRead = async () => { await notificationsAPI.markAllRead(); toast.success('All marked as read'); load() }
  const del = async (id) => { await notificationsAPI.delete(id); load() }

  const TYPE_ICONS = { high_risk_alert: '🔴', model_trained: '🤖', prediction_complete: '✅', system: '⚙️', warning: '⚠️', info: 'ℹ️', success: '✅', error: '❌', risk_increase: '📈', report_ready: '📄' }

  if (loading) return <LoadingSpinner />

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications</h1>
          <p className="text-sm text-gray-500">{data.unread_count} unread</p>
        </div>
        <div className="flex gap-2">
          <label className="flex items-center gap-2 text-sm cursor-pointer">
            <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} className="rounded text-primary-600" />
            <span className="text-gray-600 dark:text-gray-400">Unread only</span>
          </label>
          {data.unread_count > 0 && <button onClick={markAllRead} className="btn-secondary text-sm flex items-center gap-1"><Check className="w-4 h-4" /> Mark all read</button>}
        </div>
      </div>
      <div className="space-y-2">
        {data.items.length === 0 ? (
          <EmptyState icon={Bell} title="No notifications" description="You're all caught up!" />
        ) : data.items.map((n) => (
          <div key={n.id} className={`card p-4 flex items-start gap-3 transition-colors ${!n.is_read ? 'border-l-4 border-primary-500' : ''}`}>
            <span className="text-xl flex-shrink-0">{TYPE_ICONS[n.type] || 'ℹ️'}</span>
            <div className="flex-1 min-w-0">
              <div className="flex items-start justify-between gap-2">
                <p className={`text-sm font-medium ${!n.is_read ? 'text-gray-900 dark:text-white' : 'text-gray-700 dark:text-gray-300'}`}>{n.title}</p>
                <span className="text-xs text-gray-400 flex-shrink-0">{new Date(n.created_at).toLocaleString()}</span>
              </div>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-0.5">{n.message}</p>
            </div>
            <div className="flex gap-1 flex-shrink-0">
              {!n.is_read && <button onClick={() => markRead(n.id)} className="p-1 text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/20 rounded" title="Mark read"><Check className="w-4 h-4" /></button>}
              <button onClick={() => del(n.id)} className="p-1 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded" title="Delete"><Trash2 className="w-4 h-4" /></button>
            </div>
          </div>
        ))}
      </div>
      <Pagination page={page} totalPages={data.total_pages} total={data.total} pageSize={20} onPage={setPage} />
    </div>
  )
}

// ─── Settings Page ────────────────────────────────────────────────────────────
export function SettingsPage() {
  const { user, updateUser } = useAuth()
  const [passForm, setPassForm] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [savingPass, setSavingPass] = useState(false)
  const [sessions, setSessions] = useState([])

  useEffect(() => {
    authAPI.getSessions().then(({ data }) => setSessions(data)).catch(() => {})
  }, [])

  const changePass = async (e) => {
    e.preventDefault()
    if (passForm.new_password !== passForm.confirm_password) { toast.error('Passwords do not match'); return }
    setSavingPass(true)
    try {
      await authAPI.changePassword(passForm)
      toast.success('Password changed successfully')
      setPassForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (e) { toast.error(e.message) }
    finally { setSavingPass(false) }
  }

  const revokeSession = async (id) => {
    try { await authAPI.revokeSession(id); setSessions(sessions.filter((s) => s.id !== id)); toast.success('Session revoked') }
    catch { toast.error('Failed to revoke session') }
  }

  return (
    <div className="space-y-6 animate-fade-in max-w-2xl">
      <h1 className="page-title">Settings</h1>

      {/* Profile */}
      <div className="card p-6 space-y-4">
        <h2 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2"><SettingsIcon className="w-5 h-5" /> Profile</h2>
        <div className="flex items-center gap-4 p-4 bg-gray-50 dark:bg-gray-800 rounded-xl">
          <div className="w-14 h-14 bg-primary-600 rounded-full flex items-center justify-center text-white text-xl font-bold">{user?.full_name?.charAt(0)}</div>
          <div>
            <p className="font-semibold text-gray-900 dark:text-white">{user?.full_name}</p>
            <p className="text-sm text-gray-500">{user?.email}</p>
            <p className="text-xs text-gray-400 capitalize mt-0.5">{user?.role?.replace(/_/g, ' ')}</p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"><p className="text-gray-500">Username</p><p className="font-medium text-gray-900 dark:text-white">{user?.username}</p></div>
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"><p className="text-gray-500">Email Verified</p><p className={`font-medium ${user?.is_verified ? 'text-green-600' : 'text-red-600'}`}>{user?.is_verified ? '✓ Verified' : '✗ Not verified'}</p></div>
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"><p className="text-gray-500">Last Login</p><p className="font-medium text-gray-900 dark:text-white">{user?.last_login ? new Date(user.last_login).toLocaleString() : 'N/A'}</p></div>
          <div className="p-3 bg-gray-50 dark:bg-gray-800 rounded-lg"><p className="text-gray-500">MFA</p><p className={`font-medium ${user?.mfa_enabled ? 'text-green-600' : 'text-gray-500'}`}>{user?.mfa_enabled ? '✓ Enabled' : 'Disabled'}</p></div>
        </div>
      </div>

      {/* Change password */}
      <div className="card p-6">
        <h2 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2 mb-4"><Key className="w-5 h-5" /> Change Password</h2>
        <form onSubmit={changePass} className="space-y-3">
          <div><label className="label">Current Password</label><input type="password" required value={passForm.current_password} onChange={(e) => setPassForm({ ...passForm, current_password: e.target.value })} className="input-field" /></div>
          <div><label className="label">New Password</label><input type="password" required value={passForm.new_password} onChange={(e) => setPassForm({ ...passForm, new_password: e.target.value })} className="input-field" /></div>
          <div><label className="label">Confirm New Password</label><input type="password" required value={passForm.confirm_password} onChange={(e) => setPassForm({ ...passForm, confirm_password: e.target.value })} className="input-field" /></div>
          <button type="submit" disabled={savingPass} className="btn-primary flex items-center gap-2">
            {savingPass ? <Loader2 className="w-4 h-4 animate-spin" /> : <Lock className="w-4 h-4" />}
            {savingPass ? 'Changing...' : 'Change Password'}
          </button>
        </form>
      </div>

      {/* Sessions */}
      <div className="card p-6">
        <h2 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2 mb-4"><Monitor className="w-5 h-5" /> Active Sessions</h2>
        <div className="space-y-2">
          {sessions.map((s) => (
            <div key={s.id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
              <div>
                <p className="text-sm font-medium text-gray-900 dark:text-white">{s.device_info?.slice(0, 60) || 'Unknown device'}</p>
                <p className="text-xs text-gray-500">IP: {s.ip_address} • Last used: {new Date(s.last_used).toLocaleString()}</p>
              </div>
              <button onClick={() => revokeSession(s.id)} className="text-xs text-red-500 hover:text-red-700 font-medium">Revoke</button>
            </div>
          ))}
          {sessions.length === 0 && <p className="text-sm text-gray-500">No active sessions found.</p>}
        </div>
      </div>
    </div>
  )
}

// ─── Admin Panel ──────────────────────────────────────────────────────────────
export function AdminPanel() {
  const [users, setUsers] = useState([])
  const [stats, setStats] = useState(null)
  const [auditLogs, setAuditLogs] = useState([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState('users')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)

  useEffect(() => {
    Promise.all([adminAPI.systemStats(), adminAPI.auditLogs({ page_size: 20 })])
      .then(([s, l]) => { setStats(s.data); setAuditLogs(l.data.items) })
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (tab === 'users') {
      setLoading(true)
      adminAPI.listUsers({ page, page_size: 20, search }).then(({ data }) => {
        setUsers(data.items); setTotal(data.total)
      }).catch(() => {}).finally(() => setLoading(false))
    }
  }, [tab, page, search])

  const toggleUser = async (userId, isActive) => {
    try { await adminAPI.updateUser(userId, { is_active: !isActive }); toast.success('User updated'); setPage((p) => p) }
    catch (e) { toast.error(e.message) }
  }

  const ROLE_COLORS = { admin: 'text-purple-600', hr_manager: 'text-blue-600', hr_analyst: 'text-cyan-600', department_manager: 'text-green-600', viewer: 'text-gray-500' }

  const TABS = [{ id: 'users', label: 'Users', icon: Users }, { id: 'audit', label: 'Audit Logs', icon: Shield }]

  return (
    <div className="space-y-6 animate-fade-in">
      <h1 className="page-title">Admin Panel</h1>

      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard title="Total Users" value={stats.total_users} color="primary" icon={Users} />
          <StatCard title="Total Employees" value={stats.total_employees} color="blue" icon={Users} />
          <StatCard title="Departments" value={stats.total_departments} color="green" icon={Building2} />
          <StatCard title="Predictions" value={stats.total_predictions?.toLocaleString()} color="purple" icon={Shield} />
        </div>
      )}

      <div className="card">
        <div className="flex border-b border-gray-200 dark:border-gray-800">
          {TABS.map((t) => (
            <button key={t.id} onClick={() => setTab(t.id)}
              className={`flex items-center gap-2 px-6 py-3 text-sm font-medium border-b-2 transition-colors ${tab === t.id ? 'border-primary-600 text-primary-600' : 'border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300'}`}>
              <t.icon className="w-4 h-4" />{t.label}
            </button>
          ))}
        </div>

        {tab === 'users' && (
          <div className="p-5 space-y-4">
            <SearchInput value={search} onChange={(v) => { setSearch(v); setPage(1) }} placeholder="Search users..." className="max-w-xs" />
            {loading ? <LoadingSpinner /> : (
              <>
                <div className="table-wrapper">
                  <table className="table">
                    <thead><tr><th>User</th><th>Role</th><th>Status</th><th>Verified</th><th>Last Login</th><th>Actions</th></tr></thead>
                    <tbody>
                      {users.map((u) => (
                        <tr key={u.id}>
                          <td><div><p className="font-medium text-sm text-gray-900 dark:text-white">{u.full_name}</p><p className="text-xs text-gray-500">{u.email}</p></div></td>
                          <td><span className={`text-xs font-semibold capitalize ${ROLE_COLORS[u.role]}`}>{u.role?.replace(/_/g, ' ')}</span></td>
                          <td><span className={`text-xs px-2 py-0.5 rounded-full font-medium ${u.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'}`}>{u.is_active ? 'Active' : 'Inactive'}</span></td>
                          <td><span className={`text-xs ${u.is_verified ? 'text-green-600' : 'text-red-500'}`}>{u.is_verified ? '✓' : '✗'}</span></td>
                          <td className="text-xs text-gray-500">{u.last_login ? new Date(u.last_login).toLocaleDateString() : 'Never'}</td>
                          <td>
                            <button onClick={() => toggleUser(u.id, u.is_active)} className={`text-xs font-medium ${u.is_active ? 'text-red-600 hover:text-red-800' : 'text-green-600 hover:text-green-800'}`}>
                              {u.is_active ? 'Deactivate' : 'Activate'}
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <Pagination page={page} totalPages={Math.ceil(total / 20)} total={total} pageSize={20} onPage={setPage} />
              </>
            )}
          </div>
        )}

        {tab === 'audit' && (
          <div className="p-5">
            <div className="table-wrapper">
              <table className="table">
                <thead><tr><th>Action</th><th>Resource</th><th>IP</th><th>Severity</th><th>Date</th></tr></thead>
                <tbody>
                  {auditLogs.map((l) => (
                    <tr key={l.id}>
                      <td className="font-mono text-xs font-semibold text-primary-600 dark:text-primary-400">{l.action}</td>
                      <td className="text-xs text-gray-500">{l.resource_type}{l.resource_id ? ` · ${l.resource_id.slice(0, 8)}` : ''}</td>
                      <td className="text-xs font-mono text-gray-500">{l.ip_address || '—'}</td>
                      <td><span className={`text-xs px-1.5 py-0.5 rounded font-medium ${l.severity === 'warning' ? 'bg-yellow-100 text-yellow-700' : l.severity === 'critical' ? 'bg-red-100 text-red-700' : 'bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400'}`}>{l.severity}</span></td>
                      <td className="text-xs text-gray-400">{new Date(l.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
