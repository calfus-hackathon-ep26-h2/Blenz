import { dashboardMock } from './dashboard';
import { projectsMock } from './projects';
import { scansMock } from './scans';
import { findingsMock } from './findings';
import { evidencesMock } from './evidences';
import { reportsMock } from './reports';
import { billingMock } from './billing';

const EMPTY_MODULE = {
  dashboard: {
    stats: [
      { key: 'projects', label: 'Projects scanned', value: 0, icon: 'bi-folder2' },
      { key: 'open', label: 'Open findings', value: 0, icon: 'bi-exclamation-triangle' },
      { key: 'critical', label: 'Critical', value: 0, tone: 'danger', icon: 'bi-shield-exclamation' },
      { key: 'score', label: 'Compliance score', value: '—', icon: 'bi-speedometer2' },
    ],
    sources: [],
    recentScans: [],
  },
  projects: [],
  scans: [],
  findings: [],
  evidences: [],
  reports: [],
  billing: {
    plan: 'Not subscribed',
    price: '—',
    renewal: '—',
    seats: { used: 0, total: 0 },
    scans: { used: 0, total: 0 },
    invoices: [],
  },
};

const MODULE_DATA = {
  it: {
    dashboard: dashboardMock,
    projects: projectsMock,
    scans: scansMock,
    findings: findingsMock,
    evidences: evidencesMock,
    reports: reportsMock,
    billing: billingMock,
  },
};

export const moduleData = (moduleId) => MODULE_DATA[moduleId] ?? EMPTY_MODULE;
