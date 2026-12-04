import { Link } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import StatCard from '../components/common/StatCard';
import StatusBadge from '../components/common/StatusBadge';
import DataTable from '../components/common/DataTable';
import EmptyState from '../components/common/EmptyState';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import ProviderLogo from '../components/connectors/ProviderLogo';
import { findModule, modulePath } from '../config/modules';
import { api } from '../services/api';

export default function Dashboard() {
  const moduleId = useModuleId();
  const module = findModule(moduleId);
  const { data, loading } = useFetch(
    () => Promise.all([api.getDashboard(moduleId), api.getConnectors(moduleId).catch(() => [])]),
    [moduleId],
  );
  if (loading) return <Loader />;

  const [dashboard, connectors] = data;

  return (
    <>
      <PageHeader title={`${module.label} compliance overview`} subtitle="Latest scan results across connected sources." />

      <div className="row g-3 mb-4">
        {dashboard.stats.map((s) => (
          <div className="col-12 col-sm-6 col-xl-3" key={s.key}><StatCard {...s} /></div>
        ))}
      </div>

      <div className="row g-3">
        <div className="col-12 col-xl-8">
          <section className="lg-card h-100">
            <div className="flex items-center justify-between mb-3">
              <h2 className="lg-section-title mb-0">Recent scans</h2>
            </div>
            <DataTable
              columns={[
                { key: 'project', label: 'Project', render: (r) => <Link to={modulePath(moduleId, `projects/${r.projectId}`)} className="fw-semibold">{r.project}</Link> },
                { key: 'sources', label: 'Sources', render: (r) => r.sources.join(' · ') },
                { key: 'findings', label: 'Findings' },
                { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
                { key: 'startedAt', label: 'Started' },
              ]}
              rows={dashboard.recentScans}
              empty="No scans yet."
            />
          </section>
        </div>

        <div className="col-12 col-xl-4">
          <section className="lg-card h-100">
            <div className="flex items-center justify-between mb-3">
              <h2 className="lg-section-title mb-0">Connected sources</h2>
              <Link to={modulePath(moduleId, 'connectors')} className="small fw-semibold">Manage</Link>
            </div>
            {connectors.length === 0 ? (
              <EmptyState icon="bi-plug" title="No sources connected" text="Add a connector to start scanning this module.">
                <Link className="btn btn-primary btn-sm" to={modulePath(moduleId, 'connectors')}>Go to connectors</Link>
              </EmptyState>
            ) : (
              <ul className="lg-source-list list-unstyled mb-0">
                {connectors.map((c) => (
                  <li key={c.id} className="flex items-center gap-3">
                    <ProviderLogo src={c.logo_url} label={c.system_label ?? c.integration} />
                    <div className="flex-grow-1 min-w-0">
                      <strong className="d-block text-truncate">{c.name}</strong>
                      <small className="text-muted">{c.system_label ?? c.integration}</small>
                    </div>
                    <StatusBadge value={c.status} />
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </>
  );
}
