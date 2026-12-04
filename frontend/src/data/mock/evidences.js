export const evidencesMock = [
  { id: 'E-501', name: 'S3 bucket policy snapshot',        type: 'Config snapshot', source: 'AWS',        projectId: 'p-3', project: 'Data Platform',   scanId: 's-106', collected: 'Dec 3, 2:14 PM',  finding: 'F-231' },
  { id: 'E-500', name: 'IAM credential report',            type: 'Report',          source: 'AWS',        projectId: 'p-3', project: 'Data Platform',   scanId: 's-106', collected: 'Dec 3, 2:14 PM',  finding: 'F-230' },
  { id: 'E-499', name: 'Secret scan result – commit a41f', type: 'Log',             source: 'GitHub',     projectId: 'p-1', project: 'Payments API',    scanId: 's-108', collected: 'Dec 4, 9:11 AM',  finding: 'F-229' },
  { id: 'E-498', name: 'Branch protection settings',       type: 'Config snapshot', source: 'GitHub',     projectId: 'p-2', project: 'Mobile App',      scanId: 's-107', collected: 'Dec 3, 6:31 PM',  finding: 'F-228' },
  { id: 'E-497', name: 'Unassigned security tickets export',type: 'Ticket export',  source: 'Jira',       projectId: 'p-2', project: 'Mobile App',      scanId: 's-107', collected: 'Dec 3, 6:32 PM',  finding: 'F-227' },
  { id: 'E-496', name: 'Incident runbook (last edited 2025)',type: 'Document',      source: 'Confluence', projectId: 'p-6', project: 'Analytics',       scanId: 's-103', collected: 'Nov 30, 10:22 AM',finding: 'F-226' },
  { id: 'E-495', name: 'Security group rules – sg-0a12',   type: 'Config snapshot', source: 'AWS',        projectId: 'p-6', project: 'Analytics',       scanId: 's-103', collected: 'Nov 30, 10:21 AM',finding: 'F-225' },
  { id: 'E-494', name: 'Access review page',               type: 'Document',        source: 'Confluence', projectId: 'p-4', project: 'Customer Portal', scanId: 's-105', collected: 'Dec 2, 11:41 AM', finding: 'F-224' },
  { id: 'E-493', name: 'Dependabot alert list',            type: 'Report',          source: 'GitHub',     projectId: 'p-5', project: 'Internal Tools',  scanId: 's-104', collected: 'Dec 1, 4:06 PM',  finding: 'F-223' },
  { id: 'E-492', name: 'Pull request approval log',        type: 'Log',             source: 'GitHub',     projectId: 'p-1', project: 'Payments API',    scanId: 's-108', collected: 'Dec 4, 9:11 AM',  finding: '—' },
];
