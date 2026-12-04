import { Navigate, Route, Routes } from 'react-router-dom';
import ProtectedRoute from './ProtectedRoute';
import ModuleRoute from './ModuleRoute';
import MainLayout from '../layouts/MainLayout';
import Login from '../pages/auth/Login';
import Dashboard from '../pages/Dashboard';
import Projects from '../pages/Projects';
import ProjectDetail from '../pages/ProjectDetail';
import Reports from '../pages/Reports';
import Evidences from '../pages/Evidences';
import Connectors from '../pages/Connectors';
import Billing from '../pages/Billing';
import Settings from '../pages/Settings';
import { DEFAULT_MODULE_ID, modulePath } from '../config/modules';

export default function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<MainLayout />}>
          <Route path="/m/:moduleId" element={<ModuleRoute />}>
            <Route index element={<Navigate to="dashboard" replace />} />
            <Route path="dashboard" element={<Dashboard />} />
            <Route path="projects" element={<Projects />} />
            <Route path="projects/:id" element={<ProjectDetail />} />
            <Route path="reports" element={<Reports />} />
            <Route path="evidences" element={<Evidences />} />
            <Route path="connectors" element={<Connectors />} />
            <Route element={<ProtectedRoute roles={['admin']} />}>
              <Route path="billing" element={<Billing />} />
            </Route>
          </Route>

          <Route element={<ProtectedRoute roles={['admin']} />}>
            <Route path="/settings" element={<Settings />} />
          </Route>
        </Route>
      </Route>

      <Route path="/dashboard" element={<Navigate to={modulePath(DEFAULT_MODULE_ID)} replace />} />
      <Route path="*" element={<Navigate to={modulePath(DEFAULT_MODULE_ID)} replace />} />
    </Routes>
  );
}
