import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus, Upload, Download, RefreshCw, Eye, Edit, Trash2, Brain, UserX } from 'lucide-react'
import { employeesAPI, departmentsAPI } from '../../api'
import { useAuth } from '../../context/AuthContext'
import {
  LoadingSpinner, RiskBadge, Pagination, SearchInput, Select,
  ConfirmDialog, Modal, EmptyState, Alert,
} from '../../components/common'
import toast from 'react-hot-toast'
import EmployeeForm, { EmployeeDetail } from './EmployeeForm'

export default function Employees() {
  const [employees, setEmployees] = useState([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [depts, setDepts] = useState([])
  const [filters, setFilters] = useState({ search: '', department_id: '', employment_status: '', risk_level: '', attrition: '' })
  const [selected, setSelected] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [editTarget, setEditTarget] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [attritionTarget, setAttritionTarget] = useState(null)
  const [deleting, setDeleting] = useState(false)
  const { isHR } = useAuth()
  const PAGE_SIZE = 20

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const params = { page, page_size: PAGE_SIZE }
      if (filters.search) params.search = filters.search
      if (filters.department_id) params.department_id = filters.department_id
      if (filters.employment_status) params.employment_status = filters.employment_status
      if (filters.risk_level) params.risk_level = filters.risk_level
      if (filters.attrition !== '') params.attrition = filters.attrition === 'true'
      const { data } = await employeesAPI.list(params)
      setEmployees(data.items)
      setTotal(data.total)
      setTotalPages(data.total_pages)
    } catch (e) {
      toast.error('Failed to load employees')
    } finally {
      setLoading(false)
    }
  }, [page, filters])

  useEffect(() => { load() }, [load])
  useEffect(() => {
    departmentsAPI.list().then(({ data }) => setDepts(data)).catch(() => {})
  }, [])

  const handleDelete = async () => {
    setDeleting(true)
    try {
      await employeesAPI.delete(deleteTarget.id)
      toast.success('Employee deleted')
      setDeleteTarget(null)
      load()
    } catch (e) { toast.error(e.message) }
    finally { setDeleting(false) }
  }

  const handleAttrition = async () => {
    try {
      await employeesAPI.markAttrition(attritionTarget.id)
      toast.success('Employee marked as attrited')
      setAttritionTarget(null)
      load()
    } catch (e) { toast.error(e.message) }
  }

  const handleExport = async () => {
    try {
      const { data } = await employeesAPI.exportCSV()
      const url = URL.createObjectURL(new Blob([data]))
      const a = document.createElement('a')
      a.href = url; a.download = 'employees.csv'; a.click()
      URL.revokeObjectURL(url)
    } catch { toast.error('Export failed') }
  }

  const handleUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const toastId = toast.loading('Uploading...')
    try {
      const { data } = await employeesAPI.uploadCSV(file)
      toast.success(data.message, { id: toastId })
      load()
    } catch (e) {
      toast.error(e.message || 'Upload failed', { id: toastId })
    }
    e.target.value = ''
  }

  const setFilter = (k) => (v) => { setFilters((f) => ({ ...f, [k]: v })); setPage(1) }

  return (
    <div className="space-y-5 animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">Employees</h1>
          <p className="text-sm text-gray-500 dark:text-gray-400">{total} total records</p>
        </div>
        {isHR() && (
          <div className="flex items-center gap-2">
            <button onClick={handleExport} className="btn-secondary flex items-center gap-2 text-sm">
              <Download className="w-4 h-4" /> Export
            </button>
            <label className="btn-secondary flex items-center gap-2 text-sm cursor-pointer">
              <Upload className="w-4 h-4" /> Import
              <input type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={handleUpload} />
            </label>
            <button onClick={() => { setEditTarget(null); setShowForm(true) }}
              className="btn-primary flex items-center gap-2 text-sm">
              <Plus className="w-4 h-4" /> Add Employee
            </button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <SearchInput value={filters.search} onChange={setFilter('search')} placeholder="Search employees..." className="col-span-2 md:col-span-1" />
          <Select value={filters.department_id} onChange={setFilter('department_id')}
            options={depts.map((d) => ({ value: d.id, label: d.name }))} placeholder="All Departments" />
          <Select value={filters.employment_status} onChange={setFilter('employment_status')}
            options={[
              { value: 'active', label: 'Active' }, { value: 'resigned', label: 'Resigned' },
              { value: 'terminated', label: 'Terminated' }, { value: 'on_leave', label: 'On Leave' },
            ]} placeholder="All Status" />
          <Select value={filters.risk_level} onChange={setFilter('risk_level')}
            options={[
              { value: 'critical', label: '🔴 Critical' }, { value: 'high', label: '🟠 High' },
              { value: 'medium', label: '🟡 Medium' }, { value: 'low', label: '🟢 Low' },
            ]} placeholder="All Risk Levels" />
          <Select value={filters.attrition} onChange={setFilter('attrition')}
            options={[{ value: 'false', label: 'Active Only' }, { value: 'true', label: 'Attrited Only' }]}
            placeholder="All Attrition" />
        </div>
        <div className="flex justify-end mt-2">
          <button onClick={() => { setFilters({ search: '', department_id: '', employment_status: '', risk_level: '', attrition: '' }); setPage(1) }}
            className="text-sm text-gray-500 hover:text-gray-700 dark:hover:text-gray-300 flex items-center gap-1">
            <RefreshCw className="w-3 h-3" /> Clear filters
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="card">
        {loading ? (
          <LoadingSpinner text="Loading employees..." />
        ) : employees.length === 0 ? (
          <EmptyState icon={Users} title="No employees found" description="Try adjusting your filters or add new employees."
            action={isHR() && <button onClick={() => setShowForm(true)} className="btn-primary">Add First Employee</button>} />
        ) : (
          <>
            <div className="table-wrapper">
              <table className="table">
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Department</th>
                    <th>Role</th>
                    <th>Income</th>
                    <th>Satisfaction</th>
                    <th>Risk</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {employees.map((emp) => (
                    <tr key={emp.id} className="cursor-pointer" onClick={() => setSelected(emp)}>
                      <td>
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center text-primary-700 dark:text-primary-400 text-xs font-bold">
                            {emp.full_name?.charAt(0)}
                          </div>
                          <div>
                            <p className="font-medium text-gray-900 dark:text-white text-sm">{emp.full_name}</p>
                            <p className="text-xs text-gray-500">{emp.employee_id}</p>
                          </div>
                        </div>
                      </td>
                      <td className="text-sm">{emp.department_name || '—'}</td>
                      <td className="text-sm text-gray-600 dark:text-gray-400">{emp.job_role}</td>
                      <td className="text-sm font-medium">${emp.monthly_income?.toLocaleString()}</td>
                      <td>
                        <div className="flex items-center gap-1">
                          {[1,2,3,4,5].map((s) => (
                            <div key={s} className={`w-2 h-2 rounded-full ${s <= Math.round(emp.performance_rating || 0) ? 'bg-primary-500' : 'bg-gray-200 dark:bg-gray-700'}`} />
                          ))}
                        </div>
                      </td>
                      <td><RiskBadge level={emp.risk_level} /></td>
                      <td>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                          emp.employment_status === 'active'
                            ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-400'
                            : 'bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-400'
                        }`}>{emp.employment_status}</span>
                      </td>
                      <td onClick={(e) => e.stopPropagation()}>
                        <div className="flex items-center gap-1">
                          <button onClick={() => setSelected(emp)} title="View"
                            className="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg text-gray-500 hover:text-primary-600">
                            <Eye className="w-4 h-4" />
                          </button>
                          {isHR() && (
                            <>
                              <button onClick={() => { setEditTarget(emp); setShowForm(true) }} title="Edit"
                                className="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg text-gray-500 hover:text-blue-600">
                                <Edit className="w-4 h-4" />
                              </button>
                              {emp.employment_status === 'active' && (
                                <button onClick={() => setAttritionTarget(emp)} title="Mark Attrition"
                                  className="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg text-gray-500 hover:text-yellow-600">
                                  <UserX className="w-4 h-4" />
                                </button>
                              )}
                              <button onClick={() => setDeleteTarget(emp)} title="Delete"
                                className="p-1.5 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg text-gray-500 hover:text-red-600">
                                <Trash2 className="w-4 h-4" />
                              </button>
                            </>
                          )}
                        </div>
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

      {/* Modals */}
      {selected && (
        <EmployeeDetail employee={selected} onClose={() => setSelected(null)}
          onEdit={() => { setEditTarget(selected); setSelected(null); setShowForm(true) }}
          onRefresh={load} isHR={isHR()} />
      )}

      {showForm && (
        <EmployeeForm
          employee={editTarget}
          departments={depts}
          onClose={() => { setShowForm(false); setEditTarget(null) }}
          onSaved={() => { setShowForm(false); setEditTarget(null); load() }}
        />
      )}

      <ConfirmDialog open={!!deleteTarget} onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete} loading={deleting} danger
        title="Delete Employee"
        message={`Are you sure you want to delete ${deleteTarget?.full_name}? This action cannot be undone.`} />

      <ConfirmDialog open={!!attritionTarget} onClose={() => setAttritionTarget(null)}
        onConfirm={handleAttrition}
        title="Mark as Attrited"
        message={`Mark ${attritionTarget?.full_name} as having left the company?`} />
    </div>
  )
}
