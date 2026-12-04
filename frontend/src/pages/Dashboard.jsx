import { Link } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import StatCard from '../components/common/StatCard';
import StatusBadge from '../components/common/StatusBadge';
import DataTable from '../components/common/DataTable';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import { api } from '../services/api';

export default function Dashboard() {
  const { data, loading } = useFetch(api.getDashboard);
  if (loading) return <Loader />;

  return (
    <>
      <PageHeader title="IT compliance overview" subtitle="Latest scan results across connected sources." />

      <div className="row g-3 mb-4">
        {data.stats.map((s) => (
          <div className="col-12 col-sm-6 col-xl-3" key={s.key}><StatCard {...s} /></div>
        ))}
      </div>

      <div className="row g-3 mb-4">
        {data.sources.map((s) => (
          <div className="col-12 col-sm-6 col-xl-3" key={s.name}>
            <div className="lg-card flex items-center gap-3 h-100">
              <div className="lg-avatar" style={{ borderRadius: 10, background: 'var(--secondary)', color: 'var(--primary)' }}><i className={`bi ${s.icon}`} /></div>
              <div><strong className="d-block">{s.name}</strong><small className="text-success">{s.status}</small> <small className="text-muted">· {s.detail}</small></div>
            </div>
          </div>
        ))}
      </div>

      <div className="lg-card">
        <h2 className="h6 fw-bold mb-2">Recent scans</h2>
        <DataTable
          columns={[
            { key: 'project', label: 'Project', render: (r) => <Link to={`/projects/${r.projectId}`} className="fw-semibold">{r.project}</Link> },
            { key: 'sources', label: 'Sources', render: (r) => r.sources.join(' · ') },
            { key: 'findings', label: 'Findings' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
            { key: 'startedAt', label: 'Started' },
          ]}
          rows={data.recentScans}
        />
      </div>
    </>
  );
}
