export const dashboardMock = {
  stats: [
    { key: 'projects', label: 'Projects scanned', value: 12, total: 15, icon: 'bi-folder2' },
    { key: 'open', label: 'Open findings', value: 38, icon: 'bi-exclamation-triangle' },
    { key: 'critical', label: 'Critical', value: 4, tone: 'danger', icon: 'bi-shield-exclamation' },
    { key: 'score', label: 'Compliance score', value: '86%', icon: 'bi-speedometer2' },
  ],
  sources: [
    { name: 'Jira', icon: 'bi-kanban', status: 'Connected', detail: '14 projects' },
    { name: 'Confluence', icon: 'bi-journal-text', status: 'Connected', detail: '9 spaces' },
    { name: 'AWS', icon: 'bi-cloud', status: 'Connected', detail: '1 account' },
    { name: 'GitHub', icon: 'bi-github', status: 'Connected', detail: '37 repositories' },
  ],
  recentScans: [
    { id: 's-108', projectId: 'p-1', project: 'Payments API', sources: ['GitHub', 'AWS'], findings: 3, status: 'Completed', startedAt: 'Dec 4, 9:10 AM', duration: '42s' },
    { id: 's-107', projectId: 'p-2', project: 'Mobile App', sources: ['Jira', 'Confluence'], findings: 11, status: 'Needs review', startedAt: 'Dec 3, 6:30 PM', duration: '1m 5s' },
    { id: 's-106', projectId: 'p-3', project: 'Data Platform', sources: ['AWS', 'GitHub'], findings: 24, status: 'Critical', startedAt: 'Dec 3, 2:12 PM', duration: '2m 18s' },
  ],
};
