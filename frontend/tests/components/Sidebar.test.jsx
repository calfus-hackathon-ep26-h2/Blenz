import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Sidebar from '../../src/components/layout/Sidebar';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

const MODULE_NAMES = ['HR', 'Admin', 'IT', 'Labour', 'Compliance'];

describe('Sidebar', () => {
  it('lists every module', () => {
    loginAs('auditor');
    renderWithProviders(<Sidebar />);
    MODULE_NAMES.forEach((name) => expect(screen.getByRole('link', { name })).toBeInTheDocument());
  });

  it('shows the sections of the open module to everyone', () => {
    loginAs('auditor');
    renderWithProviders(<Sidebar />, { route: '/m/it/dashboard' });
    ['Dashboard', 'Projects', 'Reports', 'Evidences', 'Connectors'].forEach((name) =>
      expect(screen.getByRole('link', { name })).toBeInTheDocument(),
    );
  });

  it('hides sections of other modules', () => {
    loginAs('auditor');
    renderWithProviders(<Sidebar />, { route: '/m/hr/dashboard' });
    const modules = screen.getByRole('navigation', { name: 'Modules' });
    expect(within(modules).getByRole('link', { name: 'Projects' })).toHaveAttribute('href', '/m/hr/projects');
    expect(screen.getAllByRole('link', { name: 'Projects' })).toHaveLength(1);
  });

  it('collapses and expands a module from its chevron', async () => {
    loginAs('auditor');
    renderWithProviders(<Sidebar />, { route: '/m/it/dashboard' });
    const toggle = screen.getByRole('button', { name: 'Collapse IT' });
    await userEvent.click(toggle);
    expect(screen.queryByRole('link', { name: 'Projects' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Expand IT' }));
    expect(screen.getByRole('link', { name: 'Projects' })).toBeInTheDocument();
  });

  it('shows Billing and Settings only to admins', () => {
    loginAs('admin');
    const { unmount } = renderWithProviders(<Sidebar />, { route: '/m/it/dashboard' });
    expect(screen.getByRole('link', { name: 'Billing' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Settings' })).toBeInTheDocument();
    unmount();

    loginAs('manager');
    renderWithProviders(<Sidebar />, { route: '/m/it/dashboard' });
    expect(screen.queryByRole('link', { name: 'Billing' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Settings' })).not.toBeInTheDocument();
  });
});
