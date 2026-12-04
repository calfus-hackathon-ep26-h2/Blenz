// Single data-access layer. Login and connectors call the backend; the rest still returns mock data.
// When the backend is ready, replace each function body with a fetch() call – pages don't change.
import { DEMO_USERS } from '../data/mock/users';
import { moduleData } from '../data/mock/modules';
import { DEFAULT_MODULE_ID } from '../config/modules';

const respond = (data, ms = 200) =>
  new Promise((resolve) => setTimeout(() => resolve(structuredClone(data)), ms));

const stripPassword = ({ password, ...user }) => user;

const BACKEND_URL = (import.meta.env.VITE_BACKEND_URL ?? 'http://localhost:8000').replace(/\/$/, '');
const SESSION_KEY = 'legisgenie.session';

const sessionToken = () => {
  try {
    return JSON.parse(localStorage.getItem(SESSION_KEY))?.token ?? null;
  } catch {
    return null;
  }
};

const backend = async (path, { method = 'GET', body, auth = true } = {}) => {
  const token = auth ? sessionToken() : null;
  const res = await fetch(`${BACKEND_URL}${path}`, {
    method,
    headers: {
      ...(body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${res.status})`);
  }
  return res.status === 204 ? null : res.json();
};

export const api = {
  login: (email, password) =>
    backend('/auth/login', { method: 'POST', body: { email: email.trim(), password }, auth: false }),
  getDashboard: (moduleId = DEFAULT_MODULE_ID) => respond(moduleData(moduleId).dashboard),
  getProjects: (moduleId = DEFAULT_MODULE_ID) => respond(moduleData(moduleId).projects),
  getProject: (id, moduleId = DEFAULT_MODULE_ID) => {
    const data = moduleData(moduleId);
    const project = data.projects.find((p) => p.id === id);
    if (!project) return respond(null);
    return respond({
      ...project,
      scans: data.scans.filter((s) => s.projectId === id),
      findings: data.findings.filter((f) => f.projectId === id),
      evidences: data.evidences.filter((e) => e.projectId === id),
    });
  },
  // Replace with POST /projects/:id/scan when the backend is ready.
  runScan: (id) => respond({ projectId: id, status: 'Completed' }, 2500),
  getEvidences: (moduleId = DEFAULT_MODULE_ID) => respond(moduleData(moduleId).evidences),
  getReports: (moduleId = DEFAULT_MODULE_ID) => respond(moduleData(moduleId).reports),
  getConnectors: (moduleId = DEFAULT_MODULE_ID) => backend(`/connectors?module_id=${encodeURIComponent(moduleId)}`),
  createConnectSession: (moduleId, integration) =>
    backend('/connectors/sessions', { method: 'POST', body: { module_id: moduleId, integration } }),
  getCatalog: ({ q = '', category = '', offset = 0, limit = 48 } = {}) => {
    const params = new URLSearchParams({ q, category, offset: String(offset), limit: String(limit) });
    return backend(`/connectors/catalog?${params}`);
  },
  registerConnector: (connector) => backend('/connectors', { method: 'POST', body: connector }),
  deleteConnector: (id) => backend(`/connectors/${id}`, { method: 'DELETE' }),
  getBilling: (moduleId = DEFAULT_MODULE_ID) => respond(moduleData(moduleId).billing),
  getUsers: () => respond(DEMO_USERS.map(stripPassword)),
};
