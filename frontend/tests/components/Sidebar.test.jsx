import { screen } from '@testing-library/react';
import Sidebar from '../../src/components/layout/Sidebar';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

describe('Sidebar', () => {
  it('shows the main links to everyone', () => {
    loginAs('auditor');
    renderWithProviders(<Sidebar />);
    ['Dashboard', 'Projects', 'Reports', 'Evidences'].forEach((name) =>
      expect(screen.getByRole('link', { name })).toBeInTheDocument(),
    );
  });

  it('shows Settings only to admins', () => {
    loginAs('admin');
    const { unmount } = renderWithProviders(<Sidebar />);
    expect(screen.getByRole('link', { name: 'Settings' })).toBeInTheDocument();
    unmount();

    loginAs('manager');
    renderWithProviders(<Sidebar />);
    expect(screen.queryByRole('link', { name: 'Settings' })).not.toBeInTheDocument();
  });

  it('lists the IT domain', () => {
    loginAs('admin');
    renderWithProviders(<Sidebar />);
    expect(screen.getByText('IT')).toBeInTheDocument();
  });
});
