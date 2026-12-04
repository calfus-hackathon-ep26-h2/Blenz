import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Projects from '../../src/pages/Projects';
import { loginAs, renderWithProviders } from '../utils/renderWithProviders';

describe('Projects page', () => {
  beforeEach(() => loginAs('admin'));

  it('shows a tile for every project', async () => {
    renderWithProviders(<Projects />);
    expect(await screen.findByText('Payments API')).toBeInTheDocument();
    expect(screen.getAllByRole('link')).toHaveLength(6);
  });

  it('filters tiles with the search box', async () => {
    renderWithProviders(<Projects />);
    await screen.findByText('Payments API');
    await userEvent.type(screen.getByPlaceholderText('Search projects…'), 'mobile');
    expect(screen.getAllByRole('link')).toHaveLength(1);
    expect(screen.getByText('Mobile App')).toBeInTheDocument();
  });

  it('filters by status', async () => {
    renderWithProviders(<Projects />);
    await screen.findByText('Payments API');
    await userEvent.selectOptions(screen.getByLabelText('Status'), 'At risk');
    const tiles = screen.getAllByRole('link');
    expect(tiles).toHaveLength(1);
    expect(within(tiles[0]).getByText('Data Platform')).toBeInTheDocument();
  });

  it('shows a message when nothing matches', async () => {
    renderWithProviders(<Projects />);
    await screen.findByText('Payments API');
    await userEvent.type(screen.getByPlaceholderText('Search projects…'), 'zzzz');
    expect(screen.getByText('No projects match your search.')).toBeInTheDocument();
  });
});
