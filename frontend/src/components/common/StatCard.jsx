export default function StatCard({ label, value, total, icon, tone }) {
  return (
    <div className="lg-card h-100">
      <div className="flex items-center justify-between text-muted">
        <span>{label}</span>
        {icon && <i className={`bi ${icon}`} />}
      </div>
      <div className={`fs-2 fw-bold mt-1 ${tone ? `text-${tone}` : ''}`}>
        {value}
        {total && <span className="fs-6 fw-normal text-muted"> / {total}</span>}
      </div>
    </div>
  );
}
