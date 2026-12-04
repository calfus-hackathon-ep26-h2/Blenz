import { render, screen } from '@testing-library/react';
import StatusBadge from '../../src/components/common/StatusBadge';

describe('StatusBadge', () => {
  it.each([
    ['Compliant', 'success'],
    ['Needs review', 'warning'],
    ['At risk', 'danger'],
    ['Scheduled', 'neutral'],
  ])('shows %s with the %s style', (value, tone) => {
    render(<StatusBadge value={value} />);
    expect(screen.getByText(value)).toHaveClass(`badge-soft-${tone}`);
  });

  it('falls back to neutral for unknown values', () => {
    render(<StatusBadge value="Whatever" />);
    expect(screen.getByText('Whatever')).toHaveClass('badge-soft-neutral');
  });
});
