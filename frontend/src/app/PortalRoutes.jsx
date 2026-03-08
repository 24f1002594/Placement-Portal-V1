import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthContext'
import ProtectedRoute from '../routes/ProtectedRoute'
import DashboardRoute from '../routes/DashboardRoute'

const LandingPage = lazy(() => import('../features/landing/LandingPage'))
const LoginPage = lazy(() => import('../features/auth/AuthPages').then(module => ({ default: module.LoginPage })))
const RegisterPage = lazy(() => import('../features/auth/AuthPages').then(module => ({ default: module.RegisterPage })))
const PasswordResetPage = lazy(() => import('../features/auth/AuthPages').then(module => ({ default: module.PasswordResetPage })))
const ATSScreener = lazy(() => import('../pages/ATSScreener'))
const Analytics = lazy(() => import('../pages/Analytics'))
const RoleAnalytics = lazy(() => import('../features/analytics/RoleAnalytics'))
const StudentProfilePage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentProfilePage })))
const StudentResumePage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentResumePage })))
const StudentReportsPage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentReportsPage })))
const StudentJobsPage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentJobsPage })))
const StudentApplicationsPage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentApplicationsPage })))
const StudentSavedPage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentSavedPage })))
const StudentJobDetailsPage = lazy(() => import('../features/student/StudentRoutePages').then(module => ({ default: module.StudentJobDetailsPage })))
const CompanyOverviewPage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyOverviewPage })))
const CompanyProfilePage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyProfilePage })))
const CompanyDrivesPage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyDrivesPage })))
const CompanyCreateDrivePage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyCreateDrivePage })))
const CompanyEditDrivePage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyEditDrivePage })))
const CompanyApplicantsPage = lazy(() => import('../features/company/CompanyRoutePages').then(module => ({ default: module.CompanyApplicantsPage })))
const AdminOverviewPage = lazy(() => import('../features/admin/AdminRoutePages'))
const AdminCompaniesPage = lazy(() => import('../features/admin/AdminRoutePages').then(module => ({ default: module.AdminCompaniesPage })))
const AdminStudentsPage = lazy(() => import('../features/admin/AdminRoutePages').then(module => ({ default: module.AdminStudentsPage })))
const AdminDrivesPage = lazy(() => import('../features/admin/AdminRoutePages').then(module => ({ default: module.AdminDrivesPage })))
const AdminApplicationsPage = lazy(() => import('../features/admin/AdminRoutePages').then(module => ({ default: module.AdminApplicationsPage })))
const NotificationsPage = lazy(() => import('../features/notifications/NotificationsPage'))
const SettingsPage = lazy(() => import('../features/settings/SettingsPage'))

export default function PortalRoutes() {
  const { user, loading, busy, login, register } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  return <Suspense fallback={<div className="panel analytics-message" role="status">Loading page…</div>}>
    <Routes>
      <Route path="/" element={loading ? <PageLoading /> : user ? <Navigate to="/dashboard" replace /> : <LandingPage />} />
      <Route path="/login" element={loading ? <PageLoading /> : user ? <Navigate to="/dashboard" replace /> : <LoginPage loading={busy} onLogin={async credentials => {
        const account = await login(credentials)
        if (account) navigate(location.state?.from?.pathname || '/dashboard', { replace: true })
      }} onRegister={() => navigate('/register')} />} />
      <Route path="/register" element={loading ? <PageLoading /> : user ? <Navigate to="/dashboard" replace /> : <RegisterPage loading={busy} onRegister={async (role, values) => {
        const success = await register(role, values)
        if (success) navigate('/login')
      }} onLogin={() => navigate('/login')} />} />
      <Route path="/forgot-password" element={<PasswordResetPage />} />
      <Route path="/reset-password" element={<PasswordResetPage />} />
      <Route path="/dashboard" element={<ProtectedRoute><DashboardRoute /></ProtectedRoute>} />
      <Route path="/student" element={<ProtectedRoute allowedRoles={['student']}><DashboardRoute /></ProtectedRoute>} />
      <Route path="/student/jobs" element={<ProtectedRoute allowedRoles={['student']}><StudentJobsPage /></ProtectedRoute>} />
      <Route path="/student/jobs/:driveId" element={<ProtectedRoute allowedRoles={['student']}><StudentJobDetailsPage /></ProtectedRoute>} />
      <Route path="/student/applications" element={<ProtectedRoute allowedRoles={['student']}><StudentApplicationsPage /></ProtectedRoute>} />
      <Route path="/student/saved" element={<ProtectedRoute allowedRoles={['student']}><StudentSavedPage /></ProtectedRoute>} />
      <Route path="/student/profile" element={<ProtectedRoute allowedRoles={['student']}><StudentProfilePage /></ProtectedRoute>} />
      <Route path="/student/resume" element={<ProtectedRoute allowedRoles={['student']}><StudentResumePage /></ProtectedRoute>} />
      <Route path="/student/reports" element={<ProtectedRoute allowedRoles={['student']}><StudentReportsPage /></ProtectedRoute>} />
      <Route path="/student/*" element={<ProtectedRoute allowedRoles={['student']}><Navigate to="/student" replace /></ProtectedRoute>} />
      <Route path="/company" element={<ProtectedRoute allowedRoles={['company']}><CompanyOverviewPage /></ProtectedRoute>} />
      <Route path="/company/profile" element={<ProtectedRoute allowedRoles={['company']}><CompanyProfilePage /></ProtectedRoute>} />
      <Route path="/company/drives" element={<ProtectedRoute allowedRoles={['company']}><CompanyDrivesPage /></ProtectedRoute>} />
      <Route path="/company/drives/new" element={<ProtectedRoute allowedRoles={['company']}><CompanyCreateDrivePage /></ProtectedRoute>} />
      <Route path="/company/drives/:driveId/edit" element={<ProtectedRoute allowedRoles={['company']}><CompanyEditDrivePage /></ProtectedRoute>} />
      <Route path="/company/drives/:driveId/applicants" element={<ProtectedRoute allowedRoles={['company']}><CompanyApplicantsPage /></ProtectedRoute>} />
      <Route path="/company/*" element={<ProtectedRoute allowedRoles={['company']}><Navigate to="/company" replace /></ProtectedRoute>} />
      <Route path="/admin" element={<ProtectedRoute allowedRoles={['admin']}><AdminOverviewPage /></ProtectedRoute>} />
      <Route path="/admin/companies" element={<ProtectedRoute allowedRoles={['admin']}><AdminCompaniesPage /></ProtectedRoute>} />
      <Route path="/admin/students" element={<ProtectedRoute allowedRoles={['admin']}><AdminStudentsPage /></ProtectedRoute>} />
      <Route path="/admin/drives" element={<ProtectedRoute allowedRoles={['admin']}><AdminDrivesPage /></ProtectedRoute>} />
      <Route path="/admin/applications" element={<ProtectedRoute allowedRoles={['admin']}><AdminApplicationsPage /></ProtectedRoute>} />
      <Route path="/admin/*" element={<ProtectedRoute allowedRoles={['admin']}><Navigate to="/admin" replace /></ProtectedRoute>} />
      <Route path="/ats" element={<ATSScreener />} />
      <Route path="/analytics" element={<Analytics />} />
      <Route path="/analytics/student" element={<ProtectedRoute allowedRoles={['student']}><RoleAnalytics /></ProtectedRoute>} />
      <Route path="/analytics/company" element={<ProtectedRoute allowedRoles={['company']}><RoleAnalytics /></ProtectedRoute>} />
      <Route path="/analytics/admin" element={<ProtectedRoute allowedRoles={['admin']}><RoleAnalytics /></ProtectedRoute>} />
      <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
      <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </Suspense>
}

function PageLoading() { return <div className="panel analytics-message" role="status">Restoring your session…</div> }

