import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../../src/context/AuthContext';

export const TEST_USERS = {
  admin: { id: 1, name: 'Test Admin', email: 'admin@example.test', role: 'admin' },
  manager: { id: 2, name: 'Test Manager', email: 'manager@example.test', role: 'compliance_manager' },
  auditor: { id: 3, name: 'Test Auditor', email: 'auditor@example.test', role: 'auditor' },
};

/** Pretend a user is already logged in (same shape AuthContext stores). */
export const loginAs = (key) =>
  localStorage.setItem('legisgenie.session', JSON.stringify({ token: 't', user: TEST_USERS[key] }));

/** Render inside a router + auth provider. `route` is the starting URL. */
export function renderWithProviders(ui, { route = '/' } = {}) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>,
  );
}
