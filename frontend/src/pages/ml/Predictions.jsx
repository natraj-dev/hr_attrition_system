import { useState, useEffect, useCallback } from 'react'
import { Brain, Play, Loader2, RefreshCw, AlertTriangle, CheckCircle, Clock } from 'lucide-react'
import { mlAPI, employeesAPI } from '../../api'
import { StatCard, LoadingSpinner, RiskBadge, Pagination, SearchInput, Alert, EmptyState } from '../../components/common'
import toast from 'react-hot-toast'

export default function Predictions() {
  const [predictions, setPredictions] = useState([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [batchLoading, setBatchLoading] = useState(false)
  const [overview, setOverview] = useState(null)
  const [employees, setEmployees] = useState([])
  const [selectedEmp, setSelectedEmp] = useState('')
  const [singleLoading, setSingleLoading] = useState(false)
  const [riskFilter, setRiskFilter] = useState('')
  const PAGE_SIZE = 20

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: PAGE_SIZE }
      if (riskFilter) params.risk_level = riskFilter
      const [predRes, overviewRes] = await Promise.all([
        mlAPI.listPredictions(params),
        mlAPI.analyticsOverview(),
      ])
      setPredictions(predRes.data.items)
      setTotal(predRes.data.total)
      setTotalPages(predRes.data.total_pages)
      setOverview(overviewRes.data)
    } catch { toast.error('Failed to load predictions') }
    finally { setLoading(false) }
  }, [page, riskFilter])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    employeesAPI.list({ page_size: 200, employment_status: 'active' })
      .then(({ data }) => setEmployees(data.items))
      .catch(() => {})
  }, [])

  const runSinglePrediction = async () => {
    if (!selectedEmp) { toast.error('Select an employee'); return }
    setSingleLoading(true)
    try {
      const { data } = await mlAPI.predict(selectedEmp)
      toast.success(`Prediction: ${(data.attrition_probability * 100).toFixed(1)}% attrition risk`)
      load()
    } catch (e) {
      toast.error(e.message || 'Prediction failed. Ensure a model is deployed.')
    } finally { setSingleLoading(false) }
  }

  const runBatchPrediction = async () => {
    setBatchLoading(true)
    try {
      const { data } = await mlAPI.batchPredict({ predict_all_active: true })
      toast.success(`Batch complete: ${data.processed} employees analyzed`)
      load()
    } catch (e) {
      toast.error(e.message || 'Batch prediction failed')
    } finally { setBatchLoading(false) }
  }

  const riskColor = (level) => ({
    critical: 'text-red-600 dark:text-red-400',
    high: 'text-orange-500 dark:text-orange-400',
    medium: 'text-yellow-600 dark:text-yellow-400',
    low: 'text-green-600 dark:text-green-400',
  }[level] || 'text-gray-500')

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Predictions</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{total} total predictions</p>
        </div>
        <button onClick={runBatchPrediction} disabled={batchLoading}
          className="btn-primary flex items-center gap-2">
          {batchLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
          {batchLoading ? 'Running batch...' : 'Batch Predict All'}
        </button>
      </div>

      {/* Overview cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Total Predictions" value={total.toLocaleString()} icon={Brain} color="primary" />
        <StatCard title="High Risk Found"
          value={overview?.high_risk_employees || 0}
          subtitle="Employees flagged"
          icon={AlertTriangle} color="red" />
        <StatCard title="Model Accuracy"
          value={overview?.deployed_model?.accuracy ? `${(overview.deployed_model.accuracy * 100).toFixed(1)}%` : 'N/A'}
          subtitle={overview?.deployed_model?.name || 'No model deployed'}
          icon={CheckCircle} color="green" />
        <StatCard title="Models Available" value={overview?.model_count || 0} icon={Brain} color="blue" />
      </div>

      {!overview?.deployed_model && (
        <Alert type="warning" title="No Model Deployed"
          message="Please train and deploy an ML model first. Go to ML Models → Train Models." />
      )}

      {/* Single prediction panel */}
      <div className="card p-5">
        <h2 className="font-semibold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
          <Brain className="w-5 h-5 text-primary-600" /> Single Employee Prediction
        </h2>
        <div className="flex gap-3">
          <select value={selectedEmp} onChange={(e) => setSelectedEmp(e.target.value)}
            className="input-field flex-1">
            <option value="">-- Select an employee --</option>
            {employees.map((e) => (
              <option key={e.id} value={e.id}>
                {e.full_name} ({e.job_role}) {e.risk_score ? `• Risk: ${(e.risk_score * 100).toFixed(0)}%` : ''}
              </option>
            ))}
          </select>
          <button onClick={runSinglePrediction} disabled={singleLoading || !selectedEmp || !overview?.deployed_model}
            className="btn-primary flex items-center gap-2 px-6 whitespace-nowrap">
            {singleLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Brain className="w-4 h-4" />}
            {singleLoading ? 'Predicting...' : 'Predict'}
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex items-center gap-3">
        <span className="text-sm text-gray-500 dark:text-gray-400 whitespace-nowrap">Filter by risk:</span>
        {['', 'critical', 'high', 'medium', 'low'].map((level) => (
          <button key={level} onClick={() => { setRiskFilter(level); setPage(1) }}
            className={`text-xs px-3 py-1.5 rounded-full font-medium border transition-colors ${
              riskFilter === level
                ? 'bg-primary-600 text-white border-primary-600'
                : 'border-gray-200 dark:border-gray-700 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-800'
            }`}>
            {level ? level.charAt(0).toUpperCase() + level.slice(1) : 'All'}
          </button>
        ))}
        <button onClick={load} className="ml-auto p-1.5 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300">
          <RefreshCw className="w-4 h-4" />
        </button>
      </div>

      {/* Predictions table */}
      <div className="card">
        {loading ? (
          <LoadingSpinner text="Loading predictions..." />
        ) : predictions.length === 0 ? (
          <EmptyState icon={Brain} title="No predictions yet"
            description="Run batch predictions or predict individual employees to see results here."
            action={<button onClick={runBatchPrediction} disabled={!overview?.deployed_model} className="btn-primary">Run Batch Prediction</button>} />
        ) : (
          <>
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>Employee ID</th>
                    <th>Attrition Probability</th>
                    <th>Risk Level</th>
                    <th>Confidence</th>
                    <th>Top Risk Factor</th>
                    <th>Predicted</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {predictions.map((p) => (
                    <tr key={p.id}>
                      <td className="font-mono text-xs text-gray-600 dark:text-gray-400">
                        {p.employee_id ? p.employee_id.slice(0, 12) + '...' : '—'}
                      </td>
                      <td>
                        <div className="flex items-center gap-2">
                          <div className="w-24 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                            <div className={`h-full rounded-full transition-all ${
                              p.attrition_probability >= 0.75 ? 'bg-red-500' :
                              p.attrition_probability >= 0.5 ? 'bg-orange-400' :
                              p.attrition_probability >= 0.25 ? 'bg-yellow-400' : 'bg-green-500'
                            }`} style={{ width: `${p.attrition_probability * 100}%` }} />
                          </div>
                          <span className={`text-sm font-bold ${riskColor(p.risk_level)}`}>
                            {(p.attrition_probability * 100).toFixed(1)}%
                          </span>
                        </div>
                      </td>
                      <td><RiskBadge level={p.risk_level} /></td>
                      <td className="text-sm text-gray-600 dark:text-gray-400">
                        {p.confidence_score ? `${(p.confidence_score * 100).toFixed(0)}%` : '—'}
                      </td>
                      <td className="text-xs text-gray-500 dark:text-gray-400 max-w-[140px] truncate">
                        {p.top_risk_factors?.[0]?.label || '—'}
                      </td>
                      <td>
                        <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${
                          p.predicted_attrition
                            ? 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'
                            : 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                        }`}>
                          {p.predicted_attrition ? 'Will Leave' : 'Will Stay'}
                        </span>
                      </td>
                      <td className="text-xs text-gray-500">
                        {new Date(p.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="p-4">
              <Pagination page={page} totalPages={totalPages} total={total} pageSize={PAGE_SIZE} onPage={setPage} />
            </div>
          </>
        )}
      </div>
    </div>
  )
}
