// Single data-access layer. Today it returns mock data from src/data/mock.
// When the backend is ready, replace each function body with a fetch() call – pages don't change.
import { MOCK_USERS } from '../data/mock/users';
import { dashboardMock } from '../data/mock/dashboard';
import { projectsMock } from '../data/mock/projects';
import { scansMock } from '../data/mock/scans';
import { findingsMock } from '../data/mock/findings';
import { evidencesMock } from '../data/mock/evidences';
import { reportsMock } from '../data/mock/reports';

const respond = (data, ms = 200) =>
  new Promise((resolve) => setTimeout(() => resolve(structuredClone(data)), ms));

const stripPassword = ({ password, ...user }) => user;

export const api = {
  login: async (email, password) => {
    const user = MOCK_USERS.find(
      (u) => u.email.toLowerCase() === email.trim().toLowerCase() && u.password === password,
    );
    if (!user) throw new Error('Invalid email or password');
    return respond({ token: `mock-token-${user.id}`, user: stripPassword(user) }, 400);
  },
  getDashboard: () => respond(dashboardMock),
  getProjects: () => respond(projectsMock),
  getProject: (id) => {
    const project = projectsMock.find((p) => p.id === id);
    if (!project) return respond(null);
    return respond({
      ...project,
      scans: scansMock.filter((s) => s.projectId === id),
      findings: findingsMock.filter((f) => f.projectId === id),
      evidences: evidencesMock.filter((e) => e.projectId === id),
    });
  },
  // Replace with POST /projects/:id/scan when the backend is ready.
  runScan: (id) => respond({ projectId: id, status: 'Completed' }, 2500),
  getEvidences: () => respond(evidencesMock),
  getReports: () => respond(reportsMock),
  getUsers: () => respond(MOCK_USERS.map(stripPassword)),
};
