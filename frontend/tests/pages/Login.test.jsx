import { screen } from '@testing-library/react';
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

describe('Login page', () => {
  it('shows an error for wrong credentials', async () => {
    renderWithProviders(<App />, { route: '/login' });
    await fill('admin@example.test', 'wrong');
    expect(await screen.findByText('Invalid email or password')).toBeInTheDocument();
  });

  it('signs in and goes to the dashboard', async () => {
    renderWithProviders(<App />, { route: '/login' });
    await fill('admin@example.test', 'admin-pass');
    expect(await screen.findByText('Dashboard page')).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem('legisgenie.session')).user.role).toBe('admin');
  });

  it('skips the form when already logged in', () => {
    loginAs('admin');
    renderWithProviders(<App />, { route: '/login' });
    expect(screen.getByText('Dashboard page')).toBeInTheDocument();
  });
});
