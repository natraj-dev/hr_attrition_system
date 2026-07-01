import { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Brain, Eye, EyeOff, Loader2 } from 'lucide-react'
import { authAPI, departmentsAPI } from '../../api'
import toast from 'react-hot-toast'

const ROLES = [
  { value: 'admin', label: 'Administrator', desc: 'Full system access' },
  { value: 'hr_manager', label: 'HR Manager', desc: 'Manage HR operations' },
  { value: 'hr_analyst', label: 'HR Analyst', desc: 'Analytics and predictions' },
  { value: 'department_manager', label: 'Department Manager', desc: 'Department oversight' },
  { value: 'viewer', label: 'Viewer', desc: 'Read-only access' },
]

export default function Signup() {
  const [form, setForm] = useState({
    email: '', username: '', full_name: '', password: '',
    confirm_password: '', role: 'viewer', department_id: '',
  })
  const [depts, setDepts] = useState([])
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    departmentsAPI.list().then(({ data }) => setDepts(data)).catch(() => {})
  }, [])

  const handle = async (e) => {
    e.preventDefault()
    if (form.password !== form.confirm_password) {
      toast.error('Passwords do not match')
      return
    }
    setLoading(true)
    try {
      const payload = { ...form }
      if (!payload.department_id) delete payload.department_id
      await authAPI.signup(payload)
      toast.success('Account created! Please sign in.')
      navigate('/login')
    } catch (err) {
      toast.error(err.message || 'Signup failed')
    } finally {
      setLoading(false)
    }
  }

  const f = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary-950 via-gray-900 to-gray-950 p-4">
      <div className="w-full max-w-lg">
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-primary-600 rounded-2xl mb-4">
            <Brain className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-white">Create Account</h1>
          <p className="text-gray-400 mt-1">Join HR Attrition AI System</p>
        </div>

        <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-2xl p-8 border border-gray-200 dark:border-gray-800">
          <form onSubmit={handle} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="col-span-2">
                <label className="label">Full Name</label>
                <input type="text" required value={form.full_name} onChange={f('full_name')}
                  placeholder="John Doe" className="input-field" />
              </div>
              <div>
                <label className="label">Username</label>
                <input type="text" required value={form.username} onChange={f('username')}
                  placeholder="johndoe" className="input-field" />
              </div>
              <div>
                <label className="label">Email</label>
                <input type="email" required value={form.email} onChange={f('email')}
                  placeholder="you@company.com" className="input-field" />
              </div>
            </div>

            {/* Role selection */}
            <div>
              <label className="label">Role</label>
              <div className="grid grid-cols-1 gap-2">
                {ROLES.map((r) => (
                  <label key={r.value}
                    className={`flex items-center gap-3 p-3 rounded-lg border-2 cursor-pointer transition-colors
                      ${form.role === r.value
                        ? 'border-primary-600 bg-primary-50 dark:bg-primary-900/20'
                        : 'border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600'}`}>
                    <input type="radio" name="role" value={r.value} checked={form.role === r.value}
                      onChange={f('role')} className="text-primary-600" />
                    <div>
                      <p className={`text-sm font-medium ${form.role === r.value ? 'text-primary-700 dark:text-primary-400' : 'text-gray-900 dark:text-white'}`}>
                        {r.label}
                      </p>
                      <p className="text-xs text-gray-500 dark:text-gray-400">{r.desc}</p>
                    </div>
                  </label>
                ))}
              </div>
            </div>

            {/* Department */}
            <div>
              <label className="label">Department (optional)</label>
              <select value={form.department_id} onChange={f('department_id')} className="input-field">
                <option value="">-- Select Department --</option>
                {depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Password</label>
                <div className="relative">
                  <input type={showPass ? 'text' : 'password'} required value={form.password}
                    onChange={f('password')} placeholder="Min 8 chars" className="input-field pr-10" />
                  <button type="button" onClick={() => setShowPass(!showPass)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
                    {showPass ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>
              <div>
                <label className="label">Confirm Password</label>
                <input type="password" required value={form.confirm_password}
                  onChange={f('confirm_password')} placeholder="Repeat password" className="input-field" />
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5 flex items-center justify-center gap-2">
              {loading && <Loader2 className="w-4 h-4 animate-spin" />}
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>

          <p className="mt-5 text-center text-sm text-gray-600 dark:text-gray-400">
            Already have an account?{' '}
            <Link to="/login" className="text-primary-600 hover:text-primary-700 dark:text-primary-400 font-medium">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  )
}
