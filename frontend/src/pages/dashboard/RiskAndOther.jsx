import { useState, useEffect } from 'react'
import { AlertTriangle, TrendingUp, RefreshCw, Brain, Loader2, Download, Plus, Trash2, Sparkles, FileText } from 'lucide-react'
import { analyticsAPI, mlAPI, aiAPI, reportsAPI } from '../../api'
import { StatCard, LoadingSpinner, RiskBadge, Alert, Modal, Select, EmptyState } from '../../components/common'
import { employeesAPI, departmentsAPI } from '../../api'
import toast from 'react-hot-toast'

// ─── Risk Dashboard ───────────────────────────────────────────────────────────
export function RiskDashboard() {
  const [employees, setEmployees] = useState([])
  const [heatmap, setHeatmap] = useState([])
  const [riskDist, setRiskDist] = useState({})
  const [loading, setLoading] = useState(true)
  const [predicting, setPredicting] = useState(false)
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const PAGE = 15

  const load = async () => {
    setLoading(true)
    try {
      const [empRes, heatRes, distRes] = await Promise.all([
        employeesAPI.list({ page, page_size: PAGE, sort_by: 'risk_score', sort_desc: true }),
        analyticsAPI.riskHeatmap(),
        mlAPI.riskDistribution(),
      ])
      setEmployees(empRes.data.items)
      setTotal(empRes.data.total)
      setHeatmap(heatRes.data)
      setRiskDist(distRes.data)
    } catch { toast.error('Failed to load risk data') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [page])

  const batchPredict = async () => {
    setPredicting(true)
    try {
      const { data } = await mlAPI.batchPredict({ predict_all_active: true })
      toast.success(`Predictions complete: ${data.processed} employees analyzed`)
      load()
    } catch (e) { toast.error(e.message || 'Batch prediction failed — ensure a model is deployed') }
    finally { setPredicting(false) }
  }

  const getRiskColor = (level) => ({
    critical: 'bg-red-600', high: 'bg-red-400', medium: 'bg-yellow-400', low: 'bg-green-400',
  }[level] || 'bg-gray-300')

  if (loading) return <LoadingSpinner text="Loading risk data..." />

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Risk Dashboard</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">Employee attrition risk analysis</p>
        </div>
        <button onClick={batchPredict} disabled={predicting} className="btn-primary flex items-center gap-2">
          {predicting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
          {predicting ? 'Predicting...' : 'Run Batch Predictions'}
        </button>
      </div>

      {/* Risk stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Critical Risk" value={riskDist.critical || 0} icon={AlertTriangle} color="red" subtitle="≥75% probability" />
        <StatCard title="High Risk" value={riskDist.high || 0} icon={AlertTriangle} color="yellow" subtitle="50-75% probability" />
        <StatCard title="Medium Risk" value={riskDist.medium || 0} icon={TrendingUp} color="blue" subtitle="25-50% probability" />
        <StatCard title="Low Risk" value={riskDist.low || 0} icon={RefreshCw} color="green" subtitle="<25% probability" />
      </div>

      {/* Risk heatmap */}
      {heatmap.length > 0 && (
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Risk Heatmap by Role & Level</h2>
          <div className="table-wrapper">
            <table className="table">
              <thead>
                <tr><th>Job Role</th><th>Risk Level</th><th>Count</th><th>Avg Risk Score</th><th>Visualization</th></tr>
              </thead>
              <tbody>
                {heatmap.map((r) => (
                  <tr key={`${r.role}-${r.risk_level}`}>
                    <td className="font-medium text-sm">{r.role}</td>
                    <td><RiskBadge level={r.risk_level} /></td>
                    <td>{r.count}</td>
                    <td className="font-semibold">{(r.avg_risk * 100).toFixed(1)}%</td>
                    <td className="w-32">
                      <div className="h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                        <div className={`h-full rounded-full ${getRiskColor(r.risk_level)}`} style={{ width: `${r.avg_risk * 100}%` }} />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* High-risk employees */}
      <div className="card">
        <div className="p-5 border-b border-gray-200 dark:border-gray-800 flex justify-between">
          <h2 className="font-semibold text-gray-900 dark:text-white">Employees by Risk Score</h2>
          <span className="text-sm text-gray-500">{total} total</span>
        </div>
        {employees.length === 0 ? (
          <EmptyState icon={Brain} title="No predictions yet" description="Run batch predictions to see employee risk scores."
            action={<button onClick={batchPredict} className="btn-primary">Run Predictions</button>} />
        ) : (
          <div className="table-wrapper">
            <table className="table">
              <thead>
                <tr><th>Employee</th><th>Department</th><th>Role</th><th>Risk Score</th><th>Risk Level</th><th>Overtime</th><th>Satisfaction</th></tr>
              </thead>
              <tbody>
                {employees.map((emp) => (
                  <tr key={emp.id}>
                    <td>
                      <div className="flex items-center gap-2">
                        <div className="w-7 h-7 rounded-full bg-gray-200 dark:bg-gray-700 flex items-center justify-center text-xs font-bold">
                          {emp.full_name?.charAt(0)}
                        </div>
                        <div>
                          <p className="text-sm font-medium text-gray-900 dark:text-white">{emp.full_name}</p>
                          <p className="text-xs text-gray-500">{emp.employee_id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="text-sm text-gray-600 dark:text-gray-400">{emp.department_name || '—'}</td>
                    <td className="text-sm">{emp.job_role}</td>
                    <td>
                      <div className="flex items-center gap-2">
                        <div className="w-20 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                          <div className={`h-full rounded-full ${getRiskColor(emp.risk_level)}`}
                            style={{ width: `${(emp.risk_score || 0) * 100}%` }} />
                        </div>
                        <span className="text-xs font-semibold w-10 text-right">{emp.risk_score ? `${(emp.risk_score * 100).toFixed(0)}%` : '—'}</span>
                      </div>
                    </td>
                    <td><RiskBadge level={emp.risk_level} /></td>
                    <td><span className={`text-xs font-medium ${emp.overtime ? 'text-red-600' : 'text-green-600'}`}>{emp.overtime ? '⚠ Yes' : 'No'}</span></td>
                    <td>
                      <div className="flex gap-0.5">
                        {[1,2,3,4,5].map((s) => <div key={s} className={`w-2 h-2 rounded-full ${s <= Math.round(emp.job_satisfaction || 0) ? 'bg-primary-500' : 'bg-gray-200 dark:bg-gray-700'}`} />)}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

// ─── AI Insights Page ─────────────────────────────────────────────────────────
export function AIInsights() {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [summaryLoading, setSummaryLoading] = useState(false)
  const [summary, setSummary] = useState(null)
  const [employees, setEmployees] = useState([])
  const [departments, setDepartments] = useState([])
  const [form, setForm] = useState({ recommendation_type: 'retention', employee_id: '', department_id: '', context: '' })

  useEffect(() => {
    Promise.all([
      employeesAPI.list({ page_size: 100, employment_status: 'active' }),
      departmentsAPI.list(),
    ]).then(([e, d]) => { setEmployees(e.data.items); setDepartments(d.data) })
  }, [])

  const generate = async () => {
    setLoading(true); setResult(null)
    try {
      const payload = { recommendation_type: form.recommendation_type }
      if (form.employee_id) payload.employee_id = form.employee_id
      if (form.department_id) payload.department_id = form.department_id
      if (form.context) payload.context = form.context
      const { data } = await aiAPI.recommend(payload)
      setResult(data)
    } catch (e) { toast.error(e.message || 'AI recommendation failed') }
    finally { setLoading(false) }
  }

  const generateSummary = async () => {
    setSummaryLoading(true)
    try {
      const { data } = await aiAPI.hrSummary()
      setSummary(data)
    } catch (e) { toast.error(e.message) }
    finally { setSummaryLoading(false) }
  }

  const f = (k) => (e) => setForm({ ...form, [k]: e.target.value || e })

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">AI Insights</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">AI-powered HR recommendations</p>
        </div>
        <button onClick={generateSummary} disabled={summaryLoading} className="btn-primary flex items-center gap-2">
          {summaryLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          {summaryLoading ? 'Generating...' : 'HR Executive Summary'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Config panel */}
        <div className="card p-5 space-y-4">
          <h2 className="font-semibold text-gray-900 dark:text-white">Generate Recommendation</h2>
          <div>
            <label className="label">Recommendation Type</label>
            <select value={form.recommendation_type} onChange={(e) => setForm({ ...form, recommendation_type: e.target.value })} className="input-field">
              <option value="retention">Retention Strategy</option>
              <option value="promotion">Promotion Assessment</option>
              <option value="salary">Salary Recommendation</option>
              <option value="insights">Employee Insights</option>
            </select>
          </div>
          <div>
            <label className="label">Employee (optional)</label>
            <select value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })} className="input-field">
              <option value="">-- No specific employee --</option>
              {employees.map((e) => <option key={e.id} value={e.id}>{e.full_name} ({e.job_role})</option>)}
            </select>
          </div>
          <div>
            <label className="label">Department (optional)</label>
            <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })} className="input-field">
              <option value="">-- No specific department --</option>
              {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Additional Context</label>
            <textarea value={form.context} onChange={(e) => setForm({ ...form, context: e.target.value })}
              rows={3} placeholder="Additional context or specific questions..."
              className="input-field resize-none" />
          </div>
          <button onClick={generate} disabled={loading} className="btn-primary w-full flex items-center justify-center gap-2">
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
            {loading ? 'Generating...' : 'Generate AI Recommendation'}
          </button>
          <Alert type="info" message="Configure AI_PROVIDER in .env for best results. Supports Gemini, Groq, OpenRouter, and Ollama." />
        </div>

        {/* Result panel */}
        <div className="lg:col-span-2 card p-5">
          {!result && !loading ? (
            <div className="flex flex-col items-center justify-center h-64 text-center">
              <Sparkles className="w-12 h-12 text-gray-300 dark:text-gray-600 mb-3" />
              <p className="text-gray-500 dark:text-gray-400">Configure options and click Generate to get AI recommendations</p>
            </div>
          ) : loading ? (
            <div className="flex flex-col items-center justify-center h-64">
              <Loader2 className="w-10 h-10 animate-spin text-primary-600 mb-3" />
              <p className="text-gray-500">AI is analyzing...</p>
            </div>
          ) : (
            <div>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-semibold text-gray-900 dark:text-white capitalize">
                    {result.recommendation_type.replace('_', ' ')} Recommendation
                  </h2>
                  <p className="text-xs text-gray-500">{new Date(result.generated_at).toLocaleString()}</p>
                </div>
                <button onClick={() => navigator.clipboard.writeText(result.content).then(() => toast.success('Copied!'))}
                  className="btn-secondary text-xs">Copy</button>
              </div>
              <div className="prose prose-sm dark:prose-invert max-w-none">
                <div className="whitespace-pre-wrap text-sm text-gray-700 dark:text-gray-300 leading-relaxed bg-gray-50 dark:bg-gray-800 rounded-xl p-4 max-h-[500px] overflow-y-auto">
                  {result.content}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Executive Summary */}
      {summary && (
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900 dark:text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-primary-600" /> Executive HR Summary
            </h2>
            <p className="text-xs text-gray-500">{new Date(summary.generated_at).toLocaleString()}</p>
          </div>
          <div className="whitespace-pre-wrap text-sm text-gray-700 dark:text-gray-300 leading-relaxed bg-gradient-to-br from-primary-50 to-purple-50 dark:from-primary-900/10 dark:to-purple-900/10 rounded-xl p-5">
            {summary.summary}
          </div>
        </div>
      )}
    </div>
  )
}

// ─── Reports Page ─────────────────────────────────────────────────────────────
export function Reports() {
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ name: '', report_type: 'attrition', format: 'pdf', description: '' })

  const load = async () => {
    setLoading(true)
    try { const { data } = await reportsAPI.list(); setReports(data) }
    catch { toast.error('Failed to load reports') }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  const create = async () => {
    setCreating(true)
    try {
      await reportsAPI.create(form)
      toast.success('Report generation started')
      setShowCreate(false)
      setForm({ name: '', report_type: 'attrition', format: 'pdf', description: '' })
      setTimeout(load, 2000)
    } catch (e) { toast.error(e.message) }
    finally { setCreating(false) }
  }

  const download = async (report) => {
    if (report.status !== 'ready') { toast.error('Report not ready yet'); return }
    try {
      const { data } = await reportsAPI.download(report.id)
      const ext = report.format
      const url = URL.createObjectURL(new Blob([data]))
      const a = document.createElement('a')
      a.href = url; a.download = `${report.name}.${ext}`; a.click()
      URL.revokeObjectURL(url)
    } catch { toast.error('Download failed') }
  }

  const deleteReport = async (id) => {
    try { await reportsAPI.delete(id); toast.success('Report deleted'); load() }
    catch { toast.error('Delete failed') }
  }

  const STATUS = { pending: '🕐 Pending', generating: '⚙️ Generating', ready: '✅ Ready', failed: '❌ Failed' }
  const FORMAT_ICONS = { pdf: '📄', excel: '📊', csv: '📋' }

  if (loading) return <LoadingSpinner text="Loading reports..." />

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Reports</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{reports.length} reports</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="btn-primary flex items-center gap-2">
          <Plus className="w-4 h-4" /> Generate Report
        </button>
      </div>

      {reports.length === 0 ? (
        <EmptyState icon={FileText} title="No reports yet"
          description="Generate your first report to download HR insights."
          action={<button onClick={() => setShowCreate(true)} className="btn-primary">Create Report</button>} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {reports.map((r) => (
            <div key={r.id} className="card p-5 space-y-3">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-lg">{FORMAT_ICONS[r.format]}</p>
                  <h3 className="font-semibold text-gray-900 dark:text-white mt-1">{r.name}</h3>
                  <p className="text-xs text-gray-500 capitalize">{r.report_type.replace('_', ' ')} • {r.format.toUpperCase()}</p>
                </div>
                <span className="text-xs">{STATUS[r.status] || r.status}</span>
              </div>
              {r.description && <p className="text-xs text-gray-500">{r.description}</p>}
              <p className="text-xs text-gray-400">{new Date(r.created_at).toLocaleDateString()}</p>
              {r.file_size && <p className="text-xs text-gray-400">{(r.file_size / 1024).toFixed(1)} KB</p>}
              <div className="flex gap-2 pt-1">
                <button onClick={() => download(r)} disabled={r.status !== 'ready'}
                  className="flex-1 btn-primary text-xs py-1.5 flex items-center justify-center gap-1 disabled:opacity-40">
                  <Download className="w-3 h-3" /> Download
                </button>
                <button onClick={() => deleteReport(r.id)}
                  className="p-1.5 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20 rounded-lg">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Generate New Report"
        footer={
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowCreate(false)} className="btn-secondary">Cancel</button>
            <button onClick={create} disabled={creating || !form.name} className="btn-primary flex items-center gap-2">
              {creating ? <Loader2 className="w-4 h-4 animate-spin" /> : <FileText className="w-4 h-4" />}
              {creating ? 'Generating...' : 'Generate'}
            </button>
          </div>
        }>
        <div className="space-y-4">
          <div><label className="label">Report Name *</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="input-field" placeholder="Q4 Attrition Report" />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div><label className="label">Report Type</label>
              <select value={form.report_type} onChange={(e) => setForm({ ...form, report_type: e.target.value })} className="input-field">
                <option value="attrition">Attrition Report</option>
                <option value="risk">Risk Assessment</option>
                <option value="department">Department Analytics</option>
                <option value="analytics">Executive Analytics</option>
                <option value="ml_performance">ML Performance</option>
                <option value="employee">Employee Directory</option>
              </select>
            </div>
            <div><label className="label">Format</label>
              <select value={form.format} onChange={(e) => setForm({ ...form, format: e.target.value })} className="input-field">
                <option value="pdf">📄 PDF</option>
                <option value="excel">📊 Excel</option>
                <option value="csv">📋 CSV</option>
              </select>
            </div>
          </div>
          <div><label className="label">Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })}
              rows={2} className="input-field resize-none" placeholder="Optional description..." />
          </div>
        </div>
      </Modal>
    </div>
  )
}
