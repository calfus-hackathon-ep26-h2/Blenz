import { vi } from 'vitest';

const load = async () => {
  vi.resetModules();
  return (await import('../../src/data/mock/users')).DEMO_USERS;
};

afterEach(() => vi.unstubAllEnvs());

describe('DEMO_USERS', () => {
  it('reads users from VITE_DEMO_USERS', async () => {
    const users = await load();
    expect(users).toHaveLength(3);
    expect(users.map((u) => u.role)).toEqual(['admin', 'compliance_manager', 'auditor']);
  });

  it('returns an empty list when the variable is missing', async () => {
    vi.stubEnv('VITE_DEMO_USERS', '');
    expect(await load()).toEqual([]);
  });

  it('returns an empty list (and logs) when the JSON is invalid', async () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    vi.stubEnv('VITE_DEMO_USERS', '{not json');
    expect(await load()).toEqual([]);
    expect(spy).toHaveBeenCalled();
    spy.mockRestore();
  });

  it('returns an empty list when the JSON is not an array', async () => {
    vi.stubEnv('VITE_DEMO_USERS', '{"a":1}');
    expect(await load()).toEqual([]);
  });
});
