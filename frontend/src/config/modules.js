export const MODULES = [
  { id: 'hr', label: 'HR', icon: 'bi-people', description: 'People, onboarding and HR policies' },
  { id: 'admin', label: 'Admin', icon: 'bi-building', description: 'Facilities, vendors and access' },
  { id: 'it', label: 'IT', icon: 'bi-cpu', description: 'Jira · Confluence · AWS · GitHub' },
  { id: 'labour', label: 'Labour', icon: 'bi-briefcase', description: 'Working hours, wages and labour law' },
  { id: 'compliance', label: 'Compliance', icon: 'bi-shield-check', description: 'Company-wide policies and audits' },
];

export const DEFAULT_MODULE_ID = 'it';

export const MODULE_SECTIONS = [
  { key: 'dashboard', label: 'Dashboard', icon: 'bi-grid' },
  { key: 'projects', label: 'Projects', icon: 'bi-folder2' },
  { key: 'reports', label: 'Reports', icon: 'bi-file-earmark-text' },
  { key: 'evidences', label: 'Evidences', icon: 'bi-archive' },
  { key: 'connectors', label: 'Connectors', icon: 'bi-plug' },
  { key: 'billing', label: 'Billing', icon: 'bi-receipt', roles: ['admin'] },
];

export const findModule = (id) => MODULES.find((m) => m.id === id);

export const modulePath = (moduleId, section = 'dashboard') => `/m/${moduleId}/${section}`;
