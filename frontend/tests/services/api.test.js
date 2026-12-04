import { api } from '../../src/services/api';

describe('api.login', () => {
  it('logs in with valid credentials and never returns the password', async () => {
    const { token, user } = await api.login('admin@example.test', 'admin-pass');
    expect(token).toBeTruthy();
    expect(user.role).toBe('admin');
    expect(user).not.toHaveProperty('password');
  });

  it('ignores email case and surrounding spaces', async () => {
    const { user } = await api.login('  ADMIN@example.test ', 'admin-pass');
    expect(user.email).toBe('admin@example.test');
  });

  it('rejects a wrong password', async () => {
    await expect(api.login('admin@example.test', 'nope')).rejects.toThrow('Invalid email or password');
  });

  it('rejects an unknown user', async () => {
    await expect(api.login('who@example.test', 'x')).rejects.toThrow('Invalid email or password');
  });
});

describe('api.getUsers', () => {
  it('lists users without passwords', async () => {
    const users = await api.getUsers();
    expect(users).toHaveLength(3);
    users.forEach((u) => expect(u).not.toHaveProperty('password'));
  });
});

describe('api.getProject', () => {
  it('returns a project with its scans, findings and evidences', async () => {
    const p = await api.getProject('p-1');
    expect(p.name).toBe('Payments API');
    expect(p.scans.every((s) => s.projectId === 'p-1')).toBe(true);
    expect(p.findings.every((f) => f.projectId === 'p-1')).toBe(true);
    expect(p.evidences.every((e) => e.projectId === 'p-1')).toBe(true);
  });

  it('returns null for an unknown project', async () => {
    expect(await api.getProject('nope')).toBeNull();
  });
});

describe('list endpoints', () => {
  it('return data', async () => {
    expect((await api.getProjects()).length).toBeGreaterThan(0);
    expect((await api.getReports()).length).toBeGreaterThan(0);
    expect((await api.getEvidences()).length).toBeGreaterThan(0);
    expect((await api.getDashboard()).stats.length).toBeGreaterThan(0);
  });
});
