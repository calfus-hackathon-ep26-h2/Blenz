export const ROLES = {
  admin: { label: 'Admin', can: ['run_scan', 'manage_integrations', 'manage_users'] },
  compliance_manager: { label: 'Compliance Manager', can: ['run_scan', 'manage_integrations'] },
  auditor: { label: 'Auditor', can: [] }, // read-only
};

export const can = (role, permission) => !!ROLES[role]?.can.includes(permission);
