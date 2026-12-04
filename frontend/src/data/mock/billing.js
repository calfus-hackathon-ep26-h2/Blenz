export const billingMock = {
  plan: 'Business',
  price: '$1,200 / month',
  renewal: 'Jan 1, 2027',
  seats: { used: 14, total: 25 },
  scans: { used: 48, total: 200 },
  invoices: [
    { id: 'INV-2026-11', date: 'Dec 1, 2026', amount: '$1,200.00', status: 'Paid' },
    { id: 'INV-2026-10', date: 'Nov 1, 2026', amount: '$1,200.00', status: 'Paid' },
    { id: 'INV-2027-01', date: 'Jan 1, 2027', amount: '$1,200.00', status: 'Scheduled' },
  ],
};
