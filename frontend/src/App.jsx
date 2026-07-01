import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { ProtectedRoute, PublicRoute } from './routes/guards'
import Layout from './components/layout/Layout'

// Auth pages
import Login from './pages/auth/Login'
import Signup from './pages/auth/Signup'
import { ForgotPassword, ResetPassword, VerifyEmail } from './pages/auth/ForgotPassword'

// Dashboard & main pages
import Dashboard from './pages/dashboard/Dashboard'
import { RiskDashboard, AIInsights, Reports } from './pages/dashboard/RiskAndOther'
import { Analytics, Departments, NotificationsPage, SettingsPage, AdminPanel } from './pages/dashboard/OtherPages'

// Employees
import Employees from './pages/employees/Employees'

// ML
import MLModels from './pages/ml/MLModels'

// Predictions page (reuse ML page with prediction tab)
import Predictions from './pages/ml/Predictions'

function Unauthorized() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-950">
      <div className="text-center">
        <div className="text-6xl mb-4">🔒</div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Access Denied</h1>
        <p className="text-gray-500 dark:text-gray-400 mb-6">You don't have permission to view this page.</p>
        <a href="/dashboard" className="btn-primary inline-block">Go to Dashboard</a>
      </div>
    </div>
  )
}

function NotFound() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-950">
      <div className="text-center">
        <div className="text-8xl font-black text-gray-200 dark:text-gray-800 mb-4">404</div>
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">Page Not Found</h1>
        <p className="text-gray-500 dark:text-gray-400 mb-6">The page you're looking for doesn't exist.</p>
        <a href="/dashboard" className="btn-primary inline-block">Back to Dashboard</a>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            {/* Public routes */}
            <Route element={<PublicRoute />}>
              <Route path="/login" element={<Login />} />
              <Route path="/signup" element={<Signup />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />
              <Route path="/verify-email" element={<VerifyEmail />} />
            </Route>

            {/* Protected routes - all authenticated users */}
            <Route element={<ProtectedRoute />}>
              <Route element={<Layout />}>
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/reports" element={<Reports />} />
                <Route path="/notifications" element={<NotificationsPage />} />
                <Route path="/settings" element={<SettingsPage />} />

                {/* HR & above */}
                <Route element={<ProtectedRoute allowedRoles={['admin', 'hr_manager', 'hr_analyst', 'department_manager']} />}>
                  <Route path="/employees" element={<Employees />} />
                  <Route path="/risk" element={<RiskDashboard />} />
                  <Route path="/ai" element={<AIInsights />} />
                </Route>

                {/* HR analysts & above */}
                <Route element={<ProtectedRoute allowedRoles={['admin', 'hr_manager', 'hr_analyst']} />}>
                  <Route path="/departments" element={<Departments />} />
                  <Route path="/analytics" element={<Analytics />} />
                  <Route path="/ml" element={<MLModels />} />
                  <Route path="/predictions" element={<Predictions />} />
                </Route>

                {/* Admin only */}
                <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
                  <Route path="/admin" element={<AdminPanel />} />
                </Route>
              </Route>
            </Route>

            {/* Redirects & errors */}
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="/unauthorized" element={<Unauthorized />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  )
}
