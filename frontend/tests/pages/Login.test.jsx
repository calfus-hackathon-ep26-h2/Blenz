import { screen } from '@testing-library/react';
import { afterEach, vi } from 'vitest';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router-dom';
import Login from '../../src/pages/auth/Login';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

const App = () => (
  <Routes>
    <Route path="/login" element={<Login />} />
    <Route path="/dashboard" element={<div>Dashboard page</div>} />
  </Routes>
);

const fill = async (email, password) => {
  await userEvent.type(screen.getByLabelText('Email'), email);
  await userEvent.type(screen.getByLabelText('Password'), password);
  await userEvent.click(screen.getByRole('button', { name: 'Sign in' }));
};

const backendReplies = (status, body) =>
  vi.stubGlobal('fetch', vi.fn(() => Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }))));

describe('Login page', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('shows an error for wrong credentials', async () => {
    backendReplies(401, { detail: 'Invalid email or password' });
    renderWithProviders(<App />, { route: '/login' });
    await fill('admin@example.test', 'wrong');
    expect(await screen.findByText('Invalid email or password')).toBeInTheDocument();
  });

  it('signs in and goes to the dashboard', async () => {
    backendReplies(200, { token: 'signed-token', user: { id: 1, email: 'admin@example.test', name: 'Admin', role: 'admin' } });
    renderWithProviders(<App />, { route: '/login' });
    await fill('admin@example.test', 'admin-pass');
    expect(await screen.findByText('Dashboard page')).toBeInTheDocument();
    const session = JSON.parse(localStorage.getItem('legisgenie.session'));
    expect(session.token).toBe('signed-token');
    expect(session.user.role).toBe('admin');
  });

  it('skips the form when already logged in', () => {
    loginAs('admin');
    renderWithProviders(<App />, { route: '/login' });
    expect(screen.getByText('Dashboard page')).toBeInTheDocument();
  });
});
