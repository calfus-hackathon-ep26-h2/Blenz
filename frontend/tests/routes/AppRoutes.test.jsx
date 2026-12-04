import { screen } from '@testing-library/react';
import AppRoutes from '../../src/routes/AppRoutes';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

describe('module routes', () => {
  it('sends an unknown module to the IT dashboard', async () => {
    loginAs('admin');
    renderWithProviders(<AppRoutes />, { route: '/m/unknown/projects' });
    expect(await screen.findByRole('heading', { name: 'IT compliance overview' })).toBeInTheDocument();
  });

  it('shows the empty state for a module with no projects yet', async () => {
    loginAs('admin');
    renderWithProviders(<AppRoutes />, { route: '/m/hr/projects' });
    expect(await screen.findByText('No projects in HR yet')).toBeInTheDocument();
  });

  it('keeps the old /dashboard link working', async () => {
    loginAs('admin');
    renderWithProviders(<AppRoutes />, { route: '/dashboard' });
    expect(await screen.findByRole('heading', { name: 'IT compliance overview' })).toBeInTheDocument();
  });

  it('blocks billing for non-admin roles', async () => {
    loginAs('auditor');
    renderWithProviders(<AppRoutes />, { route: '/m/it/billing' });
    expect(await screen.findByRole('heading', { name: 'IT compliance overview' })).toBeInTheDocument();
    expect(screen.queryByRole('heading', { name: 'IT billing' })).not.toBeInTheDocument();
  });

  it('shows billing to admins', async () => {
    loginAs('admin');
    renderWithProviders(<AppRoutes />, { route: '/m/it/billing' });
    expect(await screen.findByRole('heading', { name: 'IT billing' })).toBeInTheDocument();
  });
});
