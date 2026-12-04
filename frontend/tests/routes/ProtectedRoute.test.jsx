import { screen } from '@testing-library/react';
import { Route, Routes } from 'react-router-dom';
import ProtectedRoute from '../../src/routes/ProtectedRoute';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

const App = () => (
  <Routes>
    <Route path="/login" element={<div>Login page</div>} />
    <Route path="/dashboard" element={<div>Dashboard page</div>} />
    <Route element={<ProtectedRoute />}>
      <Route path="/private" element={<div>Private page</div>} />
    </Route>
    <Route element={<ProtectedRoute roles={['admin']} />}>
      <Route path="/admin" element={<div>Admin page</div>} />
    </Route>
  </Routes>
);

describe('ProtectedRoute', () => {
  it('sends logged-out users to the login page', () => {
    renderWithProviders(<App />, { route: '/private' });
    expect(screen.getByText('Login page')).toBeInTheDocument();
  });

  it('lets a logged-in user in', () => {
    loginAs('auditor');
    renderWithProviders(<App />, { route: '/private' });
    expect(screen.getByText('Private page')).toBeInTheDocument();
  });

  it('blocks a role that is not allowed and redirects to the dashboard', () => {
    loginAs('auditor');
    renderWithProviders(<App />, { route: '/admin' });
    expect(screen.getByText('Dashboard page')).toBeInTheDocument();
    expect(screen.queryByText('Admin page')).not.toBeInTheDocument();
  });

  it('allows the permitted role', () => {
    loginAs('admin');
    renderWithProviders(<App />, { route: '/admin' });
    expect(screen.getByText('Admin page')).toBeInTheDocument();
  });
});
