export default function EmptyState({ icon = 'bi-inbox', title, text, children }) {
  return (
    <div className="lg-card text-center py-5">
      <i className={`bi ${icon} fs-1 text-muted`} />
      <h2 className="h6 fw-bold mt-3 mb-1">{title}</h2>
      {text && <p className="text-muted mb-0">{text}</p>}
      {children && <div className="mt-3">{children}</div>}
    </div>
  );
}
