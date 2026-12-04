import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Route, Routes } from 'react-router-dom';
import ProjectDetail from '../../src/pages/ProjectDetail';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

const App = () => (
  <Routes>
    <Route path="/projects/:id" element={<ProjectDetail />} />
  </Routes>
);

describe('Project detail page', () => {
  it('shows the Scan button to a manager and asks for confirmation before scanning', async () => {
    loginAs('manager');
    renderWithProviders(<App />, { route: '/projects/p-1' });
    await userEvent.click(await screen.findByRole('button', { name: /Scan$/ }));
    expect(screen.getByText('Run scan?')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByText('Run scan?')).not.toBeInTheDocument();
  });

  it('hides the Scan button from auditors', async () => {
    loginAs('auditor');
    renderWithProviders(<App />, { route: '/projects/p-1' });
    expect(await screen.findByRole('heading', { name: 'Payments API' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Scan$/ })).not.toBeInTheDocument();
  });

  it('switches tabs', async () => {
    loginAs('admin');
    renderWithProviders(<App />, { route: '/projects/p-3' });
    await userEvent.click(await screen.findByRole('button', { name: /Findings/ }));
    expect(screen.getByText('S3 bucket allows public read')).toBeInTheDocument();
  });

  it('shows a not-found message for an unknown project', async () => {
    loginAs('admin');
    renderWithProviders(<App />, { route: '/projects/nope' });
    expect(await screen.findByText(/Project not found/)).toBeInTheDocument();
  });
});
