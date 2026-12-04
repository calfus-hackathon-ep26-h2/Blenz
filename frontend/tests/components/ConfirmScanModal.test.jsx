import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';

vi.mock('../../src/services/api', () => ({ api: { runScan: vi.fn(() => Promise.resolve({ status: 'Completed' })) } }));

import ConfirmScanModal from '../../src/components/common/ConfirmScanModal';
import { api } from '../../src/services/api';

const project = { id: 'p-1', name: 'Payments API', sources: ['GitHub', 'AWS'] };

describe('ConfirmScanModal', () => {
  beforeEach(() => vi.clearAllMocks());

  it('renders nothing when closed', () => {
    render(<ConfirmScanModal open={false} project={project} onClose={() => {}} />);
    expect(screen.queryByText('Run scan?')).not.toBeInTheDocument();
  });

  it('asks for confirmation first and does not scan yet', () => {
    render(<ConfirmScanModal open project={project} onClose={() => {}} />);
    expect(screen.getByText('Run scan?')).toBeInTheDocument();
    expect(screen.getByText('Payments API')).toBeInTheDocument();
    expect(api.runScan).not.toHaveBeenCalled();
  });

  it('Cancel closes without scanning', async () => {
    const onClose = vi.fn();
    render(<ConfirmScanModal open project={project} onClose={onClose} />);
    await userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onClose).toHaveBeenCalled();
    expect(api.runScan).not.toHaveBeenCalled();
  });

  it('Run scan starts the scan and then shows completion', async () => {
    render(<ConfirmScanModal open project={project} onClose={() => {}} />);
    await userEvent.click(screen.getByRole('button', { name: 'Run scan' }));
    expect(api.runScan).toHaveBeenCalledWith('p-1');
    expect(await screen.findByText(/Scan completed/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Done' })).toBeInTheDocument();
  });
});
