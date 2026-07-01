import { useState, useEffect } from 'react'
import { employeesAPI, mlAPI } from '../../api'
import { Modal, RiskBadge, ProgressBar, Alert } from '../../components/common'
import { Brain, Mail, Phone, Building2, DollarSign, Star, TrendingUp, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'

// ─── Employee Form ────────────────────────────────────────────────────────────
export default function EmployeeForm({ employee, departments, onClose, onSaved }) {
  const editing = !!employee
  const [loading, setLoading] = useState(false)
  const [form, setForm] = useState({
    employee_id: '', first_name: '', last_name: '', email: '', phone: '',
    department_id: '', job_role: '', job_level: 1, hire_date: '',
    monthly_income: '', salary_hike_percent: 0, stock_option_level: 0,
    business_travel: 'Non-Travel', distance_from_home: 0, remote_work_percent: 0,
    overtime: false, job_satisfaction: 3, environment_satisfaction: 3,
    relationship_satisfaction: 3, work_life_balance: 3, job_involvement: 3,
    performance_rating: 3, total_working_years: 0, num_companies_worked: 0,
    training_times_last_year: 0, num_projects: 0, years_at_company: 0,
    years_in_current_role: 0, years_since_last_promotion: 0, years_with_curr_manager: 0,
    num_dependents: 0, education_level: 'bachelor', education_field: '',
    gender: '', marital_status: '', location: '', country: '',
  })

  useEffect(() => {
    if (employee) {
      setForm({
        ...form,
        ...employee,
        hire_date: employee.hire_date || '',
        department_id: employee.department_id || '',
      })
    }
  }, [employee])

  const f = (k) => (e) => {
    const v = e.target.type === 'checkbox' ? e.target.checked :
              e.target.type === 'number' ? parseFloat(e.target.value) || 0 : e.target.value
    setForm((prev) => ({ ...prev, [k]: v }))
  }

  const handle = async (e) => {
    e.preventDefault()
    setLoading(true)
    try {
      const payload = { ...form }
      if (!payload.gender) delete payload.gender
      if (!payload.marital_status) delete payload.marital_status
      if (!payload.education_level) delete payload.education_level

      if (editing) await employeesAPI.update(employee.id, payload)
      else await employeesAPI.create(payload)
      toast.success(editing ? 'Employee updated' : 'Employee created')
      onSaved()
    } catch (e) {
      toast.error(e.message || 'Failed to save employee')
    } finally { setLoading(false) }
  }

  const ratingField = (label, key) => (
    <div>
      <label className="label">{label}</label>
      <div className="flex items-center gap-2">
        <input type="range" min="1" max="5" step="0.5" value={form[key]} onChange={f(key)}
          className="flex-1 accent-primary-600" />
        <span className="w-8 text-center text-sm font-semibold text-primary-600 dark:text-primary-400">{form[key]}</span>
      </div>
    </div>
  )

  return (
    <Modal open size="xl" onClose={onClose} title={editing ? 'Edit Employee' : 'Add New Employee'}
      footer={
        <div className="flex justify-end gap-3">
          <button onClick={onClose} className="btn-secondary">Cancel</button>
          <button onClick={handle} disabled={loading} className="btn-primary flex items-center gap-2">
            {loading && <Loader2 className="w-4 h-4 animate-spin" />}
            {loading ? 'Saving...' : (editing ? 'Update Employee' : 'Create Employee')}
          </button>
        </div>
      }>
      <form onSubmit={handle} className="space-y-6">
        {/* Personal Info */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
            <span className="w-5 h-5 bg-primary-100 dark:bg-primary-900/30 text-primary-600 rounded text-xs flex items-center justify-center font-bold">1</span>
            Personal Information
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Employee ID *</label><input required value={form.employee_id} onChange={f('employee_id')} className="input-field" placeholder="EMP0001" /></div>
            <div><label className="label">First Name *</label><input required value={form.first_name} onChange={f('first_name')} className="input-field" /></div>
            <div><label className="label">Last Name *</label><input required value={form.last_name} onChange={f('last_name')} className="input-field" /></div>
            <div><label className="label">Email *</label><input required type="email" value={form.email} onChange={f('email')} className="input-field" /></div>
            <div><label className="label">Phone</label><input value={form.phone} onChange={f('phone')} className="input-field" /></div>
            <div><label className="label">Gender</label>
              <select value={form.gender} onChange={f('gender')} className="input-field">
                <option value="">Select</option>
                <option value="male">Male</option><option value="female">Female</option><option value="other">Other</option>
              </select>
            </div>
            <div><label className="label">Marital Status</label>
              <select value={form.marital_status} onChange={f('marital_status')} className="input-field">
                <option value="">Select</option>
                <option value="single">Single</option><option value="married">Married</option><option value="divorced">Divorced</option>
              </select>
            </div>
            <div><label className="label">Education Level</label>
              <select value={form.education_level} onChange={f('education_level')} className="input-field">
                <option value="high_school">High School</option><option value="associate">Associate</option>
                <option value="bachelor">Bachelor</option><option value="master">Master</option><option value="phd">PhD</option>
              </select>
            </div>
            <div><label className="label">Dependents</label><input type="number" min="0" max="10" value={form.num_dependents} onChange={f('num_dependents')} className="input-field" /></div>
            <div><label className="label">Location</label><input value={form.location} onChange={f('location')} className="input-field" placeholder="City, Country" /></div>
          </div>
        </div>

        {/* Employment */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
            <span className="w-5 h-5 bg-primary-100 dark:bg-primary-900/30 text-primary-600 rounded text-xs flex items-center justify-center font-bold">2</span>
            Employment Details
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <div><label className="label">Department *</label>
              <select required value={form.department_id} onChange={f('department_id')} className="input-field">
                <option value="">Select Department</option>
                {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>
            <div><label className="label">Job Role *</label><input required value={form.job_role} onChange={f('job_role')} className="input-field" /></div>
            <div><label className="label">Job Level</label>
              <select value={form.job_level} onChange={f('job_level')} className="input-field">
                {[1,2,3,4,5].map((l) => <option key={l} value={l}>Level {l}</option>)}
              </select>
            </div>
            <div><label className="label">Hire Date *</label><input required type="date" value={form.hire_date} onChange={f('hire_date')} className="input-field" /></div>
            <div><label className="label">Monthly Income ($) *</label><input required type="number" min="0" value={form.monthly_income} onChange={f('monthly_income')} className="input-field" /></div>
            <div><label className="label">Salary Hike %</label><input type="number" min="0" max="100" value={form.salary_hike_percent} onChange={f('salary_hike_percent')} className="input-field" /></div>
            <div><label className="label">Business Travel</label>
              <select value={form.business_travel} onChange={f('business_travel')} className="input-field">
                <option value="Non-Travel">Non-Travel</option>
                <option value="Travel_Rarely">Travel Rarely</option>
                <option value="Travel_Frequently">Travel Frequently</option>
              </select>
            </div>
            <div><label className="label">Distance from Home (km)</label><input type="number" min="0" value={form.distance_from_home} onChange={f('distance_from_home')} className="input-field" /></div>
            <div><label className="label">Remote Work %</label><input type="number" min="0" max="100" value={form.remote_work_percent} onChange={f('remote_work_percent')} className="input-field" /></div>
            <div><label className="label">Total Working Years</label><input type="number" min="0" value={form.total_working_years} onChange={f('total_working_years')} className="input-field" /></div>
            <div><label className="label">Years at Company</label><input type="number" min="0" step="0.1" value={form.years_at_company} onChange={f('years_at_company')} className="input-field" /></div>
            <div><label className="label">Years Since Promotion</label><input type="number" min="0" step="0.1" value={form.years_since_last_promotion} onChange={f('years_since_last_promotion')} className="input-field" /></div>
            <div className="flex items-center gap-3 col-span-2">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="checkbox" checked={form.overtime} onChange={f('overtime')} className="w-4 h-4 rounded text-primary-600" />
                <span className="text-sm text-gray-700 dark:text-gray-300">Overtime Required</span>
              </label>
            </div>
          </div>
        </div>

        {/* Satisfaction Ratings */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
            <span className="w-5 h-5 bg-primary-100 dark:bg-primary-900/30 text-primary-600 rounded text-xs flex items-center justify-center font-bold">3</span>
            Satisfaction & Performance (1-5)
          </h3>
          <div className="grid grid-cols-2 gap-4">
            {ratingField('Job Satisfaction', 'job_satisfaction')}
            {ratingField('Environment Satisfaction', 'environment_satisfaction')}
            {ratingField('Relationship Satisfaction', 'relationship_satisfaction')}
            {ratingField('Work-Life Balance', 'work_life_balance')}
            {ratingField('Job Involvement', 'job_involvement')}
            {ratingField('Performance Rating', 'performance_rating')}
          </div>
        </div>
      </form>
    </Modal>
  )
}

// ─── Employee Detail ──────────────────────────────────────────────────────────
export function EmployeeDetail({ employee, onClose, onEdit, onRefresh, isHR }) {
  const [predicting, setPredicting] = useState(false)
  const [prediction, setPrediction] = useState(null)

  const predict = async () => {
    setPredicting(true)
    try {
      const { data } = await mlAPI.predict(employee.id)
      setPrediction(data)
      toast.success('Prediction complete')
      onRefresh()
    } catch (e) {
      toast.error(e.message || 'Prediction failed — ensure a model is deployed')
    } finally { setPredicting(false) }
  }

  const InfoRow = ({ label, value }) => (
    <div className="flex justify-between py-2 border-b border-gray-100 dark:border-gray-800 last:border-0">
      <span className="text-sm text-gray-500 dark:text-gray-400">{label}</span>
      <span className="text-sm font-medium text-gray-900 dark:text-white">{value ?? '—'}</span>
    </div>
  )

  const RatingBar = ({ label, value }) => (
    <div className="space-y-1">
      <div className="flex justify-between text-xs">
        <span className="text-gray-500 dark:text-gray-400">{label}</span>
        <span className="font-medium text-gray-700 dark:text-gray-300">{value}/5</span>
      </div>
      <div className="h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
        <div className="h-full bg-primary-500 rounded-full" style={{ width: `${(value / 5) * 100}%` }} />
      </div>
    </div>
  )

  return (
    <Modal open size="lg" onClose={onClose} title="Employee Details"
      footer={
        <div className="flex justify-between">
          <button onClick={predict} disabled={predicting}
            className="btn-primary flex items-center gap-2">
            {predicting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
            {predicting ? 'Predicting...' : 'Run Prediction'}
          </button>
          {isHR && <button onClick={onEdit} className="btn-secondary">Edit Employee</button>}
        </div>
      }>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center gap-4 p-4 bg-gradient-to-r from-primary-50 to-purple-50 dark:from-primary-900/10 dark:to-purple-900/10 rounded-xl">
          <div className="w-16 h-16 rounded-full bg-primary-600 flex items-center justify-center text-white text-2xl font-bold">
            {employee.full_name?.charAt(0)}
          </div>
          <div className="flex-1">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white">{employee.full_name}</h2>
            <p className="text-gray-500 dark:text-gray-400">{employee.job_role} • Level {employee.job_level}</p>
            <p className="text-sm text-gray-500">{employee.department_name} • {employee.employee_id}</p>
          </div>
          <div className="text-right">
            <RiskBadge level={employee.risk_level} />
            {employee.risk_score != null && (
              <p className="text-2xl font-bold mt-1 text-gray-900 dark:text-white">
                {(employee.risk_score * 100).toFixed(0)}%
              </p>
            )}
            {employee.risk_score != null && <p className="text-xs text-gray-500">Risk Score</p>}
          </div>
        </div>

        {/* Prediction result */}
        {prediction && (
          <div className={`p-4 rounded-xl border-2 ${prediction.predicted_attrition ? 'border-red-300 bg-red-50 dark:bg-red-900/10' : 'border-green-300 bg-green-50 dark:bg-green-900/10'}`}>
            <div className="flex items-center justify-between mb-2">
              <h3 className="font-semibold text-gray-900 dark:text-white">Latest Prediction</h3>
              <RiskBadge level={prediction.risk_level} />
            </div>
            <p className="text-3xl font-bold text-gray-900 dark:text-white">{(prediction.attrition_probability * 100).toFixed(1)}%</p>
            <p className="text-sm text-gray-500">Attrition probability</p>
            {prediction.top_risk_factors?.length > 0 && (
              <div className="mt-3">
                <p className="text-xs font-semibold text-gray-700 dark:text-gray-300 mb-1">Top Risk Factors:</p>
                {prediction.top_risk_factors.slice(0, 3).map((f) => (
                  <div key={f.feature} className="flex justify-between text-xs py-1">
                    <span className="text-gray-600 dark:text-gray-400">{f.label}</span>
                    <span className="font-medium text-red-600">{(f.impact * 100).toFixed(1)}% impact</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        <div className="grid grid-cols-2 gap-6">
          {/* Employment details */}
          <div>
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2 flex items-center gap-1.5">
              <Building2 className="w-4 h-4" /> Employment
            </h3>
            <InfoRow label="Department" value={employee.department_name} />
            <InfoRow label="Hire Date" value={employee.hire_date} />
            <InfoRow label="Years at Company" value={`${employee.years_at_company?.toFixed(1)} yrs`} />
            <InfoRow label="Monthly Income" value={`$${employee.monthly_income?.toLocaleString()}`} />
            <InfoRow label="Salary Hike" value={`${employee.salary_hike_percent}%`} />
            <InfoRow label="Overtime" value={employee.overtime ? '✓ Yes' : '✗ No'} />
            <InfoRow label="Business Travel" value={employee.business_travel} />
          </div>

          {/* Contact */}
          <div>
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2 flex items-center gap-1.5">
              <Mail className="w-4 h-4" /> Contact & Personal
            </h3>
            <InfoRow label="Email" value={employee.email} />
            <InfoRow label="Phone" value={employee.phone} />
            <InfoRow label="Location" value={employee.location} />
            <InfoRow label="Gender" value={employee.gender} />
            <InfoRow label="Marital Status" value={employee.marital_status} />
            <InfoRow label="Education" value={employee.education_level} />
            <InfoRow label="Dependents" value={employee.num_dependents} />
          </div>
        </div>

        {/* Satisfaction ratings */}
        <div>
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-1.5">
            <Star className="w-4 h-4" /> Satisfaction Ratings
          </h3>
          <div className="grid grid-cols-2 gap-3">
            <RatingBar label="Job Satisfaction" value={employee.job_satisfaction} />
            <RatingBar label="Environment Satisfaction" value={employee.environment_satisfaction} />
            <RatingBar label="Work-Life Balance" value={employee.work_life_balance} />
            <RatingBar label="Job Involvement" value={employee.job_involvement} />
            <RatingBar label="Performance Rating" value={employee.performance_rating} />
            <RatingBar label="Manager Rating" value={employee.manager_rating} />
          </div>
        </div>
      </div>
    </Modal>
  )
}
