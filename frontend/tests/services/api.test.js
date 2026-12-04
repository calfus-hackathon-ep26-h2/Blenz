import { afterEach, vi } from 'vitest';
import { api } from '../../src/services/api';

describe('api.login', () => {
  const reply = (status, body) => Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }));

  afterEach(() => vi.unstubAllGlobals());

  it('posts credentials to the backend and returns the token and user', async () => {
    const fetchMock = vi.fn(() => reply(200, { token: 't-1', user: { id: 1, email: 'a@b.co', role: 'admin' } }));
    vi.stubGlobal('fetch', fetchMock);
    const { token, user } = await api.login('  A@b.co ', 'pw');
    expect(token).toBe('t-1');
    expect(user.role).toBe('admin');
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toMatch(/\/auth\/login$/);
    expect(JSON.parse(init.body)).toEqual({ email: 'A@b.co', password: 'pw' });
    expect(init.headers).not.toHaveProperty('Authorization');
  });

  it('shows the backend message for a wrong password', async () => {
    vi.stubGlobal('fetch', vi.fn(() => reply(401, { detail: 'Invalid email or password' })));
    await expect(api.login('a@b.co', 'nope')).rejects.toThrow('Invalid email or password');
  });
});

describe('api.getUsers', () => {
  it('lists users without passwords', async () => {
    const users = await api.getUsers();
    expect(users.length).toBeGreaterThan(0);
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
