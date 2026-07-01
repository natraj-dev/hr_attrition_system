import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Users, AlertTriangle, TrendingDown, Brain, BarChart3, Shield, Activity, Zap } from 'lucide-react'
import { Line, Doughnut, Bar } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Title, Tooltip, Legend, Filler } from 'chart.js'
import { analyticsAPI, mlAPI } from '../../api'
import { StatCard, LoadingSpinner, RiskBadge, Alert } from '../../components/common'
import { useAuth } from '../../context/AuthContext'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Title, Tooltip, Legend, Filler)

const chartDefaults = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { labels: { color: '#9ca3af', font: { size: 12 } } } },
  scales: {
    x: { ticks: { color: '#9ca3af' }, grid: { color: '#1f2937' } },
    y: { ticks: { color: '#9ca3af' }, grid: { color: '#1f2937' } },
  },
}

export default function Dashboard() {
  const [dash, setDash] = useState(null)
  const [trends, setTrends] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const { user } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    Promise.all([
      analyticsAPI.dashboard(),
      analyticsAPI.attritionTrends(12),
    ]).then(([d, t]) => {
      setDash(d.data)
      setTrends(t.data)
    }).catch((e) => setError(e.message || 'Failed to load dashboard'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner text="Loading dashboard..." />
  if (error) return <Alert type="error" title="Dashboard Error" message={error} />

  const attritionTrendChart = {
    labels: trends.map((t) => t.label),
    datasets: [{
      label: 'Attrition Count',
      data: trends.map((t) => t.attrition_count),
      borderColor: '#4f46e5',
      backgroundColor: 'rgba(79,70,229,0.1)',
      fill: true,
      tension: 0.4,
    }, {
      label: 'Attrition Rate %',
      data: trends.map((t) => t.attrition_rate),
      borderColor: '#ef4444',
      backgroundColor: 'rgba(239,68,68,0.1)',
      fill: true,
      tension: 0.4,
      yAxisID: 'y1',
    }],
  }

  const riskDoughnut = {
    labels: ['High/Critical', 'Medium', 'Low'],
    datasets: [{
      data: [
        (dash?.risk_distribution?.high || 0) + (dash?.risk_distribution?.critical || 0),
        dash?.risk_distribution?.medium || 0,
        dash?.risk_distribution?.low || 0,
      ],
      backgroundColor: ['#ef4444', '#f59e0b', '#22c55e'],
      borderWidth: 0,
    }],
  }

  const deptChart = {
    labels: dash?.dept_risk_breakdown?.slice(0, 8).map((d) => d.name) || [],
    datasets: [{
      label: 'Attrition Rate %',
      data: dash?.dept_risk_breakdown?.slice(0, 8).map((d) => d.attrition_rate) || [],
      backgroundColor: '#4f46e5',
      borderRadius: 6,
    }],
  }

  const satisfactionChart = {
    labels: ['Job Sat.', 'Env. Sat.', 'Rel. Sat.', 'Work-Life', 'Involvement'],
    datasets: [{
      label: 'Avg Score (out of 5)',
      data: dash?.satisfaction_overview ? Object.values(dash.satisfaction_overview) : [],
      backgroundColor: ['#4f46e5', '#06b6d4', '#10b981', '#f59e0b', '#8b5cf6'],
      borderRadius: 6,
    }],
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Dashboard</h1>
          <p className="text-gray-500 dark:text-gray-400 mt-0.5">
            Welcome back, <span className="font-medium text-gray-700 dark:text-gray-300">{user?.full_name}</span>
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={() => navigate('/predictions')} className="btn-primary flex items-center gap-2">
            <Brain className="w-4 h-4" /> Run Predictions
          </button>
        </div>
      </div>

      {/* Model status */}
      {!dash?.model_name && (
        <Alert type="warning" title="No Model Deployed"
          message="Train and deploy an ML model to enable predictions. Go to ML Models → Train Models." />
      )}

      {/* Stats grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Total Employees" value={dash?.total_employees?.toLocaleString() || 0}
          subtitle={`${dash?.active_employees} active`} icon={Users} color="primary"
          onClick={() => navigate('/employees')} />
        <StatCard title="Attrition Rate" value={`${dash?.attrition_rate?.toFixed(1) || 0}%`}
          subtitle={`${dash?.attrition_count} employees left`} icon={TrendingDown} color="red" />
        <StatCard title="High Risk" value={dash?.high_risk_employees || 0}
          subtitle="Need immediate attention" icon={AlertTriangle} color="yellow"
          onClick={() => navigate('/risk')} />
        <StatCard title="Model Accuracy" value={dash?.model_accuracy ? `${(dash.model_accuracy * 100).toFixed(1)}%` : 'N/A'}
          subtitle={dash?.model_name || 'No model deployed'} icon={Brain} color="purple"
          onClick={() => navigate('/ml')} />
      </div>

      {/* Charts row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Attrition Trends (12 months)</h2>
          <div className="h-64">
            <Line data={attritionTrendChart} options={{
              ...chartDefaults,
              scales: {
                ...chartDefaults.scales,
                y1: { type: 'linear', display: true, position: 'right', ticks: { color: '#9ca3af' }, grid: { drawOnChartArea: false } },
              },
            }} />
          </div>
        </div>
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Risk Distribution</h2>
          <div className="h-48">
            <Doughnut data={riskDoughnut} options={{ ...chartDefaults, scales: undefined, cutout: '70%' }} />
          </div>
          <div className="grid grid-cols-3 gap-2 mt-4">
            {[
              { label: 'High/Critical', count: (dash?.risk_distribution?.high || 0) + (dash?.risk_distribution?.critical || 0), color: 'text-red-500' },
              { label: 'Medium', count: dash?.risk_distribution?.medium || 0, color: 'text-yellow-500' },
              { label: 'Low', count: dash?.risk_distribution?.low || 0, color: 'text-green-500' },
            ].map((r) => (
              <div key={r.label} className="text-center">
                <p className={`text-xl font-bold ${r.color}`}>{r.count}</p>
                <p className="text-xs text-gray-500 dark:text-gray-400">{r.label}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Charts row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Attrition by Department</h2>
          <div className="h-56">
            <Bar data={deptChart} options={{ ...chartDefaults, indexAxis: 'y' }} />
          </div>
        </div>
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Satisfaction Overview</h2>
          <div className="h-56">
            <Bar data={satisfactionChart} options={{
              ...chartDefaults,
              scales: { ...chartDefaults.scales, y: { ...chartDefaults.scales?.y, max: 5 } },
            }} />
          </div>
        </div>
      </div>

      {/* Recent predictions */}
      {dash?.recent_predictions?.length > 0 && (
        <div className="card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-gray-900 dark:text-white">Recent Predictions</h2>
            <button onClick={() => navigate('/predictions')} className="text-sm text-primary-600 dark:text-primary-400 hover:underline">
              View all →
            </button>
          </div>
          <div className="table-wrapper">
            <table className="table">
              <thead>
                <tr>
                  <th>Employee ID</th>
                  <th>Risk Probability</th>
                  <th>Risk Level</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {dash.recent_predictions.map((p) => (
                  <tr key={p.id}>
                    <td className="font-mono text-xs">{p.employee_id?.slice(0, 8)}...</td>
                    <td>
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-2 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                          <div className="h-full rounded-full bg-primary-500"
                            style={{ width: `${(p.probability * 100).toFixed(0)}%` }} />
                        </div>
                        <span className="text-xs w-10 text-right">{(p.probability * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td><RiskBadge level={p.risk_level} /></td>
                    <td className="text-xs text-gray-500">{new Date(p.created_at).toLocaleDateString()}</td>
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
