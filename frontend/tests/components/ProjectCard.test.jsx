import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import ProjectCard from '../../src/components/common/ProjectCard';

const project = {
  id: 'p-9', name: 'Demo Project', description: 'A demo.', owner: 'Someone', sources: ['GitHub', 'AWS'],
  score: 72, openFindings: 8, critical: 2, lastScan: 'Dec 1', status: 'At risk',
};

const renderCard = (p = project) =>
  render(<MemoryRouter><ProjectCard project={p} /></MemoryRouter>);

describe('ProjectCard', () => {
  it('shows the project details', () => {
    renderCard();
    expect(screen.getByText('Demo Project')).toBeInTheDocument();
    expect(screen.getByText('At risk')).toBeInTheDocument();
    expect(screen.getByText('72%')).toBeInTheDocument();
    expect(screen.getByText('GitHub')).toBeInTheDocument();
    expect(screen.getByText('(2 critical)')).toBeInTheDocument();
  });

  it('links to the project page', () => {
    renderCard();
    expect(screen.getByRole('link')).toHaveAttribute('href', '/m/it/projects/p-9');
  });

  it('hides the critical count when there are none', () => {
    renderCard({ ...project, critical: 0 });
    expect(screen.queryByText(/critical/)).not.toBeInTheDocument();
  });
});
