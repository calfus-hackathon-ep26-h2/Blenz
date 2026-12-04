const TONES = {
  Completed: 'success', Connected: 'success', Ready: 'success', Resolved: 'success', Active: 'success', Compliant: 'success',
  'Needs review': 'warning', Medium: 'warning', Open: 'warning',
  'In progress': 'info',
  High: 'danger', Critical: 'danger', 'At risk': 'danger', Failed: 'danger', Disconnected: 'danger',
  Low: 'neutral', Scheduled: 'neutral', Upcoming: 'info', Paid: 'success',
};

export default function StatusBadge({ value }) {
  return <span className={`badge badge-soft badge-soft-${TONES[value] ?? 'neutral'}`}>{value}</span>;
}
