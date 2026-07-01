import { useState, useEffect, useCallback } from 'react'
import { Brain, Play, CheckCircle, Rocket, BarChart3, RefreshCw, Loader2, Upload, Database } from 'lucide-react'
import { Radar, Bar } from 'react-chartjs-2'
import { Chart as ChartJS, RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend, CategoryScale, LinearScale, BarElement } from 'chart.js'
import { mlAPI } from '../../api'
import { StatCard, LoadingSpinner, Alert, Modal, EmptyState } from '../../components/common'
import toast from 'react-hot-toast'

ChartJS.register(RadialLinearScale, PointElement, LineElement, Filler, Tooltip, Legend, CategoryScale, LinearScale, BarElement)

const MODEL_TYPES = [
  { value: 'logistic_regression', label: 'Logistic Regression', desc: 'Fast, interpretable baseline', color: 'blue' },
  { value: 'random_forest', label: 'Random Forest', desc: 'Ensemble, handles non-linearity', color: 'green' },
  { value: 'xgboost', label: 'XGBoost', desc: 'Gradient boosting, high performance', color: 'yellow' },
  { value: 'neural_network', label: 'Neural Network', desc: 'Deep learning (TensorFlow)', color: 'purple' },
]

const STATUS_COLORS = {
  training: 'text-yellow-500 bg-yellow-50 dark:bg-yellow-900/20',
  trained: 'text-blue-500 bg-blue-50 dark:bg-blue-900/20',
  deployed: 'text-green-500 bg-green-50 dark:bg-green-900/20',
  failed: 'text-red-500 bg-red-50 dark:bg-red-900/20',
  archived: 'text-gray-500 bg-gray-50 dark:bg-gray-800',
}

export default function MLModels() {
  const [models, setModels] = useState([])
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)
  const [training, setTraining] = useState(false)
  const [showTrain, setShowTrain] = useState(false)
  const [showDataset, setShowDataset] = useState(false)
  const [datasets, setDatasets] = useState([])
  const [selectedTypes, setSelectedTypes] = useState(['logistic_regression', 'random_forest', 'xgboost'])
  const [testSize, setTestSize] = useState(0.2)
  const [deploying, setDeploying] = useState(null)
  const [uploadFile, setUploadFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [pollInterval, setPollInterval] = useState(null)

  const load = useCallback(async () => {
    try {
      const [modelsRes, overviewRes] = await Promise.all([mlAPI.listModels(), mlAPI.analyticsOverview()])
      setModels(modelsRes.data)
      setOverview(overviewRes.data)
    } catch { toast.error('Failed to load ML data') }
    finally { setLoading(false) }
  }, [])

  useEffect(() => { load() }, [load])

  const startTraining = async () => {
    if (!selectedTypes.length) { toast.error('Select at least one model type'); return }
    setTraining(true)
    try {
      await mlAPI.train({ model_types: selectedTypes, test_size: testSize, auto_deploy_best: true })
      toast.success('Training started! Models will appear shortly.')
      setShowTrain(false)
      // Poll for updates
      const interval = setInterval(load, 5000)
      setPollInterval(interval)
      setTimeout(() => { clearInterval(interval); setTraining(false) }, 120000)
    } catch (e) {
      toast.error(e.message || 'Training failed')
      setTraining(false)
    }
  }

  useEffect(() => () => { if (pollInterval) clearInterval(pollInterval) }, [pollInterval])

  const deployModel = async (modelId) => {
    setDeploying(modelId)
    try {
      await mlAPI.deployModel(modelId)
      toast.success('Model deployed successfully!')
      load()
    } catch (e) { toast.error(e.message) }
    finally { setDeploying(null) }
  }

  const handleDatasetUpload = async () => {
    if (!uploadFile) return
    setUploading(true)
    try {
      await mlAPI.uploadDataset(uploadFile, uploadFile.name, '')
      toast.success('Dataset uploaded successfully')
      setUploadFile(null)
      setShowDataset(false)
      mlAPI.listDatasets().then(({ data }) => setDatasets(data))
    } catch (e) { toast.error(e.message) }
    finally { setUploading(false) }
  }

  useEffect(() => {
    mlAPI.listDatasets().then(({ data }) => setDatasets(data)).catch(() => {})
  }, [])

  const deployedModel = models.find((m) => m.is_deployed)

  // Comparison chart
  const comparisonChart = {
    labels: models.filter((m) => m.accuracy).map((m) => m.name.replace('Gradient Boosting', 'XGB').slice(0, 12)),
    datasets: [
      { label: 'Accuracy', data: models.filter((m) => m.accuracy).map((m) => +(m.accuracy * 100).toFixed(1)), backgroundColor: '#4f46e5', borderRadius: 4 },
      { label: 'F1 Score', data: models.filter((m) => m.f1_score).map((m) => +(m.f1_score * 100).toFixed(1)), backgroundColor: '#06b6d4', borderRadius: 4 },
      { label: 'ROC-AUC', data: models.filter((m) => m.roc_auc).map((m) => +(m.roc_auc * 100).toFixed(1)), backgroundColor: '#10b981', borderRadius: 4 },
    ],
  }

  if (loading) return <LoadingSpinner text="Loading ML models..." />

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">ML Models</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{models.length} models trained</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setShowDataset(true)} className="btn-secondary flex items-center gap-2">
            <Database className="w-4 h-4" /> Upload Dataset
          </button>
          <button onClick={() => setShowTrain(true)} className="btn-primary flex items-center gap-2">
            <Play className="w-4 h-4" /> Train Models
          </button>
          <button onClick={load} className="btn-secondary p-2"><RefreshCw className="w-4 h-4" /></button>
        </div>
      </div>

      {/* Overview stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard title="Deployed Model" value={overview?.deployed_model?.name || 'None'}
          subtitle={overview?.deployed_model ? `Accuracy: ${(overview.deployed_model.accuracy * 100).toFixed(1)}%` : 'Train to deploy'}
          icon={Rocket} color="green" />
        <StatCard title="Total Predictions" value={overview?.total_predictions?.toLocaleString() || 0}
          icon={Brain} color="primary" />
        <StatCard title="High Risk Employees" value={overview?.high_risk_employees || 0}
          icon={BarChart3} color="red" />
        <StatCard title="Models Trained" value={overview?.model_count || 0}
          icon={CheckCircle} color="blue" />
      </div>

      {/* Deployed model highlight */}
      {deployedModel && (
        <div className="card p-5 border-2 border-green-200 dark:border-green-800 bg-green-50 dark:bg-green-900/10">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-100 dark:bg-green-900/30 rounded-xl flex items-center justify-center">
                <Rocket className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="font-semibold text-gray-900 dark:text-white">✓ Deployed: {deployedModel.name}</p>
                <p className="text-sm text-gray-500">{deployedModel.model_type} • v{deployedModel.version}</p>
              </div>
            </div>
            <div className="grid grid-cols-4 gap-6 text-center">
              {[
                { label: 'Accuracy', val: deployedModel.accuracy },
                { label: 'Precision', val: deployedModel.precision },
                { label: 'Recall', val: deployedModel.recall },
                { label: 'F1 Score', val: deployedModel.f1_score },
              ].map((m) => (
                <div key={m.label}>
                  <p className="text-xl font-bold text-gray-900 dark:text-white">{m.val ? `${(m.val * 100).toFixed(1)}%` : '—'}</p>
                  <p className="text-xs text-gray-500">{m.label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Comparison chart */}
      {models.filter((m) => m.accuracy).length > 0 && (
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-4">Model Performance Comparison</h2>
          <div className="h-64">
            <Bar data={comparisonChart} options={{
              responsive: true, maintainAspectRatio: false,
              plugins: { legend: { labels: { color: '#9ca3af' } } },
              scales: {
                x: { ticks: { color: '#9ca3af' }, grid: { color: '#1f2937' } },
                y: { ticks: { color: '#9ca3af', callback: (v) => v + '%' }, grid: { color: '#1f2937' }, max: 100 },
              },
            }} />
          </div>
        </div>
      )}

      {/* Models list */}
      <div className="card">
        <div className="p-5 border-b border-gray-200 dark:border-gray-800">
          <h2 className="font-semibold text-gray-900 dark:text-white">All Models</h2>
        </div>
        {models.length === 0 ? (
          <EmptyState icon={Brain} title="No models trained yet"
            description="Train your first model to start predicting attrition"
            action={<button onClick={() => setShowTrain(true)} className="btn-primary">Train First Model</button>} />
        ) : (
          <div className="table-wrapper">
            <table className="table">
              <thead>
                <tr>
                  <th>Model</th><th>Type</th><th>Version</th>
                  <th>Accuracy</th><th>F1</th><th>ROC-AUC</th>
                  <th>Train Samples</th><th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr key={m.id} className={m.is_deployed ? 'bg-green-50/50 dark:bg-green-900/5' : ''}>
                    <td>
                      <div className="flex items-center gap-2">
                        {m.is_deployed && <span className="text-xs bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400 px-1.5 py-0.5 rounded font-medium">LIVE</span>}
                        {m.is_best && !m.is_deployed && <span className="text-xs bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded font-medium">BEST</span>}
                        <span className="font-medium text-sm text-gray-900 dark:text-white">{m.name}</span>
                      </div>
                    </td>
                    <td className="text-sm text-gray-500">{m.model_type}</td>
                    <td className="text-xs font-mono text-gray-500">v{m.version?.slice(-6)}</td>
                    <td className="font-semibold text-sm">{m.accuracy ? `${(m.accuracy * 100).toFixed(1)}%` : '—'}</td>
                    <td className="text-sm">{m.f1_score ? `${(m.f1_score * 100).toFixed(1)}%` : '—'}</td>
                    <td className="text-sm">{m.roc_auc ? `${(m.roc_auc * 100).toFixed(1)}%` : '—'}</td>
                    <td className="text-sm text-gray-500">{m.train_samples?.toLocaleString() || '—'}</td>
                    <td>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${STATUS_COLORS[m.status]}`}>
                        {m.status}
                      </span>
                    </td>
                    <td>
                      {!m.is_deployed && m.status === 'trained' && (
                        <button onClick={() => deployModel(m.id)} disabled={deploying === m.id}
                          className="text-xs btn-primary py-1 px-2 flex items-center gap-1">
                          {deploying === m.id ? <Loader2 className="w-3 h-3 animate-spin" /> : <Rocket className="w-3 h-3" />}
                          Deploy
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Datasets */}
      {datasets.length > 0 && (
        <div className="card p-5">
          <h2 className="font-semibold text-gray-900 dark:text-white mb-3">Uploaded Datasets</h2>
          <div className="space-y-2">
            {datasets.map((d) => (
              <div key={d.id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-800 rounded-lg">
                <div>
                  <p className="text-sm font-medium text-gray-900 dark:text-white">{d.name}</p>
                  <p className="text-xs text-gray-500">{d.num_rows?.toLocaleString()} rows × {d.num_columns} cols</p>
                </div>
                <span className={`text-xs px-2 py-0.5 rounded-full ${d.is_processed ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-600'}`}>
                  {d.is_processed ? 'Processed' : 'Pending'}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Train Modal */}
      <Modal open={showTrain} onClose={() => setShowTrain(false)} title="Train ML Models"
        footer={
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowTrain(false)} className="btn-secondary">Cancel</button>
            <button onClick={startTraining} disabled={training} className="btn-primary flex items-center gap-2">
              {training ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4" />}
              {training ? 'Training...' : 'Start Training'}
            </button>
          </div>
        }>
        <div className="space-y-5">
          <Alert type="info" message="Training uses current employee data or uploaded datasets. The best-performing model is automatically deployed." />
          <div>
            <label className="label">Select Model Types</label>
            <div className="space-y-2">
              {MODEL_TYPES.map((mt) => (
                <label key={mt.value} className="flex items-center gap-3 p-3 rounded-lg border border-gray-200 dark:border-gray-700 cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800">
                  <input type="checkbox" checked={selectedTypes.includes(mt.value)}
                    onChange={(e) => {
                      if (e.target.checked) setSelectedTypes([...selectedTypes, mt.value])
                      else setSelectedTypes(selectedTypes.filter((t) => t !== mt.value))
                    }} className="w-4 h-4 text-primary-600 rounded" />
                  <div>
                    <p className="text-sm font-medium text-gray-900 dark:text-white">{mt.label}</p>
                    <p className="text-xs text-gray-500">{mt.desc}</p>
                  </div>
                </label>
              ))}
            </div>
          </div>
          <div>
            <label className="label">Test Size: {(testSize * 100).toFixed(0)}%</label>
            <input type="range" min="0.1" max="0.4" step="0.05" value={testSize}
              onChange={(e) => setTestSize(parseFloat(e.target.value))}
              className="w-full accent-primary-600" />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>10%</span><span>40%</span>
            </div>
          </div>
        </div>
      </Modal>

      {/* Dataset Upload Modal */}
      <Modal open={showDataset} onClose={() => setShowDataset(false)} title="Upload Training Dataset"
        footer={
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowDataset(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleDatasetUpload} disabled={!uploadFile || uploading} className="btn-primary flex items-center gap-2">
              {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
              {uploading ? 'Uploading...' : 'Upload Dataset'}
            </button>
          </div>
        }>
        <div className="space-y-4">
          <Alert type="info" message="Upload a CSV or Excel file with employee data. The file should contain an 'Attrition' column (Yes/No)." />
          <div className="border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-xl p-8 text-center">
            <Database className="w-10 h-10 text-gray-400 mx-auto mb-3" />
            <p className="text-gray-600 dark:text-gray-400 mb-3">Drop your dataset here or</p>
            <label className="btn-primary cursor-pointer">
              Browse Files
              <input type="file" accept=".csv,.xlsx,.xls" className="hidden"
                onChange={(e) => setUploadFile(e.target.files?.[0])} />
            </label>
            {uploadFile && (
              <p className="mt-3 text-sm text-green-600 dark:text-green-400">
                ✓ Selected: {uploadFile.name} ({(uploadFile.size / 1024).toFixed(1)} KB)
              </p>
            )}
          </div>
          <p className="text-xs text-gray-500">Supported formats: CSV, Excel (.xlsx, .xls) • Max size: 50MB</p>
        </div>
      </Modal>
    </div>
  )
}
