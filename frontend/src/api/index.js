import axios from 'axios'
import toast from 'react-hot-toast'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor - attach access token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) config.headers.Authorization = `Bearer ${token}`
    return config
  },
  (error) => Promise.reject(error),
)

// Response interceptor - handle 401, refresh token
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config

    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const refreshToken = localStorage.getItem('refresh_token')
      if (refreshToken) {
        try {
          const resp = await axios.post('/api/v1/auth/refresh', { refresh_token: refreshToken })
          const { access_token } = resp.data
          localStorage.setItem('access_token', access_token)
          original.headers.Authorization = `Bearer ${access_token}`
          return api(original)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      } else {
        localStorage.clear()
        window.location.href = '/login'
      }
    }

    const msg = error.response?.data?.detail || error.message || 'Something went wrong'
    if (error.response?.status === 429) {
      toast.error('Too many requests. Please slow down.')
    } else if (error.response?.status === 403) {
      toast.error('Access denied. Insufficient permissions.')
    } else if (error.response?.status >= 500) {
      toast.error('Server error. Please try again.')
    }

    return Promise.reject({ ...error, message: msg })
  },
)

// Auth
export const authAPI = {
  signup: (data) => api.post('/auth/signup', data),
  login: (data) => api.post('/auth/login', data),
  logout: (refreshToken) => api.post('/auth/logout', { refresh_token: refreshToken }),
  refresh: (refreshToken) => api.post('/auth/refresh', { refresh_token: refreshToken }),
  me: () => api.get('/auth/me'),
  changePassword: (data) => api.post('/auth/change-password', data),
  forgotPassword: (email) => api.post('/auth/forgot-password', { email }),
  resetPassword: (data) => api.post('/auth/reset-password', data),
  verifyEmail: (token) => api.post('/auth/verify-email', { token }),
  getSessions: () => api.get('/auth/sessions'),
  revokeSession: (id) => api.delete(`/auth/sessions/${id}`),
  setupMFA: () => api.post('/auth/mfa/setup'),
  enableMFA: (token) => api.post('/auth/mfa/enable', { token }),
  disableMFA: (password) => api.post('/auth/mfa/disable', { current_password: password }),
}

// Employees
export const employeesAPI = {
  list: (params) => api.get('/employees', { params }),
  get: (id) => api.get(`/employees/${id}`),
  create: (data) => api.post('/employees', data),
  update: (id, data) => api.put(`/employees/${id}`, data),
  delete: (id) => api.delete(`/employees/${id}`),
  stats: () => api.get('/employees/stats'),
  markAttrition: (id, reason) => api.post(`/employees/${id}/mark-attrition`, null, { params: { reason } }),
  uploadCSV: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/employees/upload/csv', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  exportCSV: () => api.get('/employees/export/csv', { responseType: 'blob' }),
}

// Departments
export const departmentsAPI = {
  list: () => api.get('/departments'),
  get: (id) => api.get(`/departments/${id}`),
  create: (data) => api.post('/departments', data),
  update: (id, data) => api.put(`/departments/${id}`, data),
  delete: (id) => api.delete(`/departments/${id}`),
  analytics: (id) => api.get(`/departments/${id}/analytics`),
}

// ML
export const mlAPI = {
  train: (data) => api.post('/ml/train', data),
  listModels: () => api.get('/ml/models'),
  getModel: (id) => api.get(`/ml/models/${id}`),
  deployedModel: () => api.get('/ml/models/deployed'),
  deployModel: (id) => api.post(`/ml/models/${id}/deploy`),
  predict: (employeeId) => api.post(`/ml/predict/${employeeId}`),
  batchPredict: (data) => api.post('/ml/predict/batch', data),
  listPredictions: (params) => api.get('/ml/predictions', { params }),
  modelComparison: () => api.get('/ml/models/comparison'),
  riskDistribution: () => api.get('/ml/risk/distribution'),
  analyticsOverview: () => api.get('/ml/analytics/overview'),
  uploadDataset: (file, name, description) => {
    const form = new FormData()
    form.append('file', file)
    if (name) form.append('name', name)
    if (description) form.append('description', description)
    return api.post('/ml/datasets/upload', form, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  listDatasets: () => api.get('/ml/datasets'),
}

// Analytics
export const analyticsAPI = {
  dashboard: () => api.get('/analytics/dashboard'),
  attritionTrends: (months) => api.get('/analytics/attrition-trends', { params: { months } }),
  satisfactionHeatmap: () => api.get('/analytics/satisfaction-heatmap'),
  riskHeatmap: () => api.get('/analytics/risk-heatmap'),
}

// Notifications
export const notificationsAPI = {
  list: (params) => api.get('/notifications', { params }),
  markRead: (id) => api.post(`/notifications/${id}/read`),
  markAllRead: () => api.post('/notifications/read-all'),
  delete: (id) => api.delete(`/notifications/${id}`),
}

// Reports
export const reportsAPI = {
  list: () => api.get('/reports'),
  create: (data) => api.post('/reports', data),
  get: (id) => api.get(`/reports/${id}`),
  download: (id) => api.get(`/reports/${id}/download`, { responseType: 'blob' }),
  delete: (id) => api.delete(`/reports/${id}`),
}

// AI
export const aiAPI = {
  recommend: (data) => api.post('/ai/recommend', data),
  hrSummary: () => api.get('/ai/hr-summary'),
}

// Admin
export const adminAPI = {
  listUsers: (params) => api.get('/admin/users', { params }),
  updateUser: (id, data) => api.put(`/admin/users/${id}`, data),
  deleteUser: (id) => api.delete(`/admin/users/${id}`),
  auditLogs: (params) => api.get('/admin/audit-logs', { params }),
  securityLogs: (params) => api.get('/admin/security-logs', { params }),
  systemStats: () => api.get('/admin/system-stats'),
}

export default api
