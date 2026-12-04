import { render, screen } from '@testing-library/react';
import DataTable from '../../src/components/common/DataTable';

const columns = [
  { key: 'name', label: 'Name' },
  { key: 'size', label: 'Size', render: (r) => `${r.size} MB` },
];

describe('DataTable', () => {
  it('renders headers and rows, using custom renderers', () => {
    render(<DataTable columns={columns} rows={[{ id: 1, name: 'alpha', size: 5 }]} />);
    expect(screen.getByText('Name')).toBeInTheDocument();
    expect(screen.getByText('alpha')).toBeInTheDocument();
    expect(screen.getByText('5 MB')).toBeInTheDocument();
  });

  it('shows the empty message when there are no rows', () => {
    render(<DataTable columns={columns} rows={[]} empty="Nothing here" />);
    expect(screen.getByText('Nothing here')).toBeInTheDocument();
  });
});
