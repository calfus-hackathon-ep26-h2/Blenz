import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, vi } from 'vitest';
import ConnectorPicker from '../../src/components/connectors/ConnectorPicker';
import { api } from '../../src/services/api';
import { renderWithProviders } from '../utils/renderWithProviders';

const PAGE = {
  total: 1,
  categories: ['dev-tools'],
  items: [
    { key: 'github-pat', label: 'GitHub (PAT)', categories: ['dev-tools'], auth_mode: 'API_KEY', logo_url: null, integration_key: 'github' },
  ],
};

describe('ConnectorPicker', () => {
  afterEach(() => vi.restoreAllMocks());

  it('lists only platforms ready to connect, and selecting one reports it', async () => {
    const spy = vi.spyOn(api, 'getCatalog').mockResolvedValue(PAGE);
    const onSelect = vi.fn();
    renderWithProviders(<ConnectorPicker selectedKey={null} onSelect={onSelect} />);
    expect(await screen.findByText('GitHub (PAT)')).toBeInTheDocument();
    expect(spy).toHaveBeenCalledWith(expect.objectContaining({ q: '' }));
    expect(screen.queryByText(/Needs setup/)).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /GitHub/ }));
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ integration_key: 'github' }));
  });

  it('searches the catalog as you type', async () => {
    const spy = vi.spyOn(api, 'getCatalog').mockResolvedValue(PAGE);
    renderWithProviders(<ConnectorPicker selectedKey={null} onSelect={vi.fn()} />);
    await screen.findByText('GitHub (PAT)');
    await userEvent.type(screen.getByLabelText('Search platforms'), 'jira');
    await waitFor(() => expect(spy).toHaveBeenLastCalledWith(expect.objectContaining({ q: 'jira' })));
  });
});
