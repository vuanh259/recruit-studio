import { lazy, Suspense } from 'react';
import { Route, Routes, useLocation } from 'react-router-dom';
import WorkspaceLayout from '../components/layout/WorkspaceLayout.jsx';
import { Loading } from '../components/ui/Primitives.jsx';
import { RequireAuth } from '../context/AuthContext.jsx';
const AuthPage = lazy(() => import('../pages/AuthPage.jsx'));
const TeamPage = lazy(() => import('../pages/TeamPage.jsx'));
const UsagePage = lazy(() => import('../pages/UsagePage.jsx'));
const LandingPage = lazy(() => import('../pages/LandingPage.jsx'));
const DashboardPage = lazy(() => import('../pages/DashboardPage.jsx'));
const JobsPage = lazy(() => import('../pages/JobsPage.jsx'));
const CandidatesPage = lazy(() => import('../pages/CandidatesPage.jsx'));
const ResultsPage = lazy(() => import('../pages/ResultsPage.jsx'));
const WorkflowPage = lazy(() => import('../pages/WorkflowPage.jsx'));
const TalentPoolPage = lazy(() => import('../pages/TalentPoolPage.jsx'));
const GuidePage = lazy(() => import('../pages/GuidePage.jsx'));
const NotFoundPage = lazy(() => import('../pages/NotFoundPage.jsx'));
export default function App() {
  const location = useLocation();
  return <Suspense fallback={<Loading />}><Routes location={location}>
    <Route path="/" element={<LandingPage />} />
    <Route path="/login" element={<AuthPage key="login" />} />
    <Route path="/register" element={<AuthPage key="register" register />} />
    <Route element={<RequireAuth />}><Route element={<WorkspaceLayout />}>
      <Route path="guide" element={<GuidePage />} />
      <Route path="usage" element={<UsagePage />} />
      <Route path="dashboard" element={<DashboardPage />} />
      <Route path="jds" element={<JobsPage />} />
      <Route path="workflow" element={<WorkflowPage />} />
      <Route path="candidates" element={<CandidatesPage />} />
      <Route path="approved" element={<CandidatesPage view="approved" />} />
      <Route path="results" element={<ResultsPage />} />
      <Route path="pool" element={<TalentPoolPage />} />
      <Route element={<RequireAuth managerOnly />}><Route path="admin/users" element={<TeamPage />} /></Route>
    </Route></Route>
    <Route path="*" element={<NotFoundPage />} />
  </Routes></Suspense>;
}
