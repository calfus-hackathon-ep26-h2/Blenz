import { Link } from 'react-router-dom';
import StatusBadge from './StatusBadge';
import SourceIcons from './SourceIcons';
import useModuleId from '../../hooks/useModuleId';
import { modulePath } from '../../config/modules';

export default function ProjectCard({ project: p }) {
  const moduleId = useModuleId();
  return (
    <Link to={modulePath(moduleId, `projects/${p.id}`)} className="lg-card lg-card-link d-block h-100 text-decoration-none text-reset">
      <div className="flex items-start justify-between gap-2 mb-1">
        <h2 className="h6 fw-bold mb-0">{p.name}</h2>
        <StatusBadge value={p.status} />
      </div>
      <p className="text-muted small mb-3">{p.description}</p>

      <SourceIcons sources={p.sources} />

      <div className="mt-3">
        <div className="flex justify-between small mb-1">
          <span className="text-muted">Compliance score</span><strong>{p.score}%</strong>
        </div>
        <div className="progress" style={{ height: 6 }}>
          <div className="progress-bar" style={{ width: `${p.score}%`, background: 'var(--primary)' }} />
        </div>
      </div>

      <div className="flex justify-between small mt-3 pt-3 border-top">
        <span><strong>{p.openFindings}</strong> <span className="text-muted">open findings</span>
          {p.critical > 0 && <span className="text-danger ms-1">({p.critical} critical)</span>}
        </span>
        <span className="text-muted">{p.lastScan}</span>
      </div>
      <div className="small text-muted mt-1"><i className="bi bi-person me-1" />{p.owner}</div>
    </Link>
  );
}
