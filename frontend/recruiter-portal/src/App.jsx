import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './routes/ProtectedRoute';
import DashboardLayout from './components/layout/DashboardLayout';
import LoginPage from './pages/auth/LoginPage';
import SignupPage from './pages/auth/SignupPage';
import DashboardPage from './pages/DashboardPage';
import JobsPage from './pages/jobs/JobsPage';
import JobFormPage from './pages/jobs/JobFormPage';
import JobDetailsPage from './pages/jobs/JobDetailsPage';
import ManualResumeUploadPage from './pages/upload/ManualResumeUploadPage';
import CandidatesPage from './pages/candidates/CandidatesPage';
import CandidateDetailsPage from './pages/candidates/CandidateDetailsPage';
import ApplicationsPage from './pages/applications/ApplicationsPage';
import ApplicationDetailsPage from './pages/applications/ApplicationDetailsPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/new" element={<JobFormPage />} />
            <Route path="/jobs/:jobId" element={<JobDetailsPage />} />
            <Route path="/jobs/:jobId/edit" element={<JobFormPage />} />
            <Route path="/upload" element={<ManualResumeUploadPage />} />
            <Route path="/candidates" element={<CandidatesPage />} />
            <Route path="/candidates/:candidateId" element={<CandidateDetailsPage />} />
            <Route path="/applications" element={<ApplicationsPage />} />
            <Route path="/applications/:applicationId" element={<ApplicationDetailsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
