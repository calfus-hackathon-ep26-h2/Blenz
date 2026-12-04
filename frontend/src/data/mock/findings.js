export const findingsMock = [
  { id: 'F-231', title: 'S3 bucket allows public read',                 projectId: 'p-3', project: 'Data Platform',   source: 'AWS',        severity: 'Critical', status: 'Open',        detected: 'Dec 3' },
  { id: 'F-230', title: 'IAM user without MFA',                         projectId: 'p-3', project: 'Data Platform',   source: 'AWS',        severity: 'Critical', status: 'Open',        detected: 'Dec 3' },
  { id: 'F-229', title: 'Secret committed in repository history',       projectId: 'p-1', project: 'Payments API',    source: 'GitHub',     severity: 'Critical', status: 'In progress', detected: 'Dec 4' },
  { id: 'F-228', title: 'Branch protection disabled on main',           projectId: 'p-2', project: 'Mobile App',      source: 'GitHub',     severity: 'High',     status: 'Open',        detected: 'Dec 3' },
  { id: 'F-227', title: 'Security tickets without assignee',            projectId: 'p-2', project: 'Mobile App',      source: 'Jira',       severity: 'Medium',   status: 'Open',        detected: 'Dec 3' },
  { id: 'F-226', title: 'Runbook not updated in 12 months',             projectId: 'p-6', project: 'Analytics',       source: 'Confluence', severity: 'Low',      status: 'Open',        detected: 'Nov 30' },
  { id: 'F-225', title: 'Security group open to 0.0.0.0/0 on port 22',  projectId: 'p-6', project: 'Analytics',       source: 'AWS',        severity: 'High',     status: 'In progress', detected: 'Nov 30' },
  { id: 'F-224', title: 'Access review page missing owner',             projectId: 'p-4', project: 'Customer Portal', source: 'Confluence', severity: 'Low',      status: 'Resolved',    detected: 'Dec 2' },
  { id: 'F-223', title: 'Dependabot alerts older than 30 days',         projectId: 'p-5', project: 'Internal Tools',  source: 'GitHub',     severity: 'Medium',   status: 'Open',        detected: 'Dec 1' },
];
