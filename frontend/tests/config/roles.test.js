import { can } from '../../src/config/roles';

describe('can()', () => {
  it('lets admin do everything', () => {
    expect(can('admin', 'run_scan')).toBe(true);
    expect(can('admin', 'manage_users')).toBe(true);
  });

  it('lets a compliance manager run scans but not manage users', () => {
    expect(can('compliance_manager', 'run_scan')).toBe(true);
    expect(can('compliance_manager', 'manage_users')).toBe(false);
  });

  it('keeps the auditor read-only', () => {
    expect(can('auditor', 'run_scan')).toBe(false);
  });

  it('denies unknown roles and missing roles', () => {
    expect(can('hacker', 'run_scan')).toBe(false);
    expect(can(undefined, 'run_scan')).toBe(false);
  });
});
