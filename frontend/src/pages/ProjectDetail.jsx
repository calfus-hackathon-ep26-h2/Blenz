import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import StatCard from '../components/common/StatCard';
import StatusBadge from '../components/common/StatusBadge';
import SourceIcons from '../components/common/SourceIcons';
import DataTable from '../components/common/DataTable';
import Tabs from '../components/common/Tabs';
import Loader from '../components/common/Loader';
import ConfirmScanModal from '../components/common/ConfirmScanModal';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { modulePath } from '../config/modules';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function ProjectDetail() {
  const { id } = useParams();
  const moduleId = useModuleId();
  const { can } = useAuth();
  const [tab, setTab] = useState('overview');
  const [confirmOpen, setConfirmOpen] = useState(false);
  const { data: p, loading } = useFetch(() => api.getProject(id, moduleId), [id, moduleId]);

  if (loading) return <Loader />;
  if (!p) return <p className="text-muted">Project not found. <Link to={modulePath(moduleId, 'projects')}>Back to projects</Link></p>;

  const tabs = [
    { key: 'overview', label: 'Overview' },
    { key: 'findings', label: 'Findings', count: p.findings.length },
    { key: 'scans', label: 'Scan history', count: p.scans.length },
    { key: 'evidence', label: 'Evidence', count: p.evidences.length },
  ];

  return (
    <>
      <Link to={modulePath(moduleId, 'projects')} className="text-muted text-decoration-none small"><i className="bi bi-arrow-left me-1" />Projects</Link>
      <div className="mt-2" />
      <PageHeader
        title={p.name}
        subtitle={p.description}
        actions={can('run_scan') && (
          <button className="btn btn-primary" onClick={() => setConfirmOpen(true)}><i className="bi bi-play-fill me-1" />Scan</button>
        )}
      />

      <div className="row g-3 mb-4">
        <div className="col-6 col-xl-3"><StatCard label="Compliance score" value={`${p.score}%`} icon="bi-speedometer2" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Open findings" value={p.openFindings} icon="bi-exclamation-triangle" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Critical" value={p.critical} tone={p.critical ? 'danger' : undefined} icon="bi-shield-exclamation" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Last scan" value={<span className="fs-6">{p.lastScan}</span>} icon="bi-clock-history" /></div>
      </div>

      <Tabs tabs={tabs} active={tab} onChange={setTab} />

      <div className="lg-card">
        {tab === 'overview' && (
          <div className="row g-4">
            <div className="col-md-6">
              <div className="text-muted small mb-1">Status</div><StatusBadge value={p.status} />
              <div className="text-muted small mt-3 mb-1">Owner</div><div>{p.owner}</div>
            </div>
            <div className="col-md-6">
              <div className="text-muted small mb-1">Connected sources</div><SourceIcons sources={p.sources} />
            </div>
          </div>
        )}

        {tab === 'findings' && (
          <DataTable
            columns={[
              { key: 'id', label: 'ID' },
              { key: 'title', label: 'Finding', render: (r) => <strong>{r.title}</strong> },
              { key: 'source', label: 'Source' },
              { key: 'severity', label: 'Severity', render: (r) => <StatusBadge value={r.severity} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'detected', label: 'Detected' },
            ]}
            rows={p.findings}
            empty="No findings for this project."
          />
        )}

        {tab === 'scans' && (
          <DataTable
            columns={[
              { key: 'id', label: 'Scan' },
              { key: 'sources', label: 'Sources', render: (r) => r.sources.join(' · ') },
              { key: 'findings', label: 'Findings' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'startedAt', label: 'Started' },
              { key: 'duration', label: 'Duration' },
              { key: 'triggeredBy', label: 'Triggered by' },
            ]}
            rows={p.scans}
            empty="No scans yet."
          />
        )}

        {tab === 'evidence' && (
          <DataTable
            columns={[
              { key: 'name', label: 'Evidence', render: (r) => <strong>{r.name}</strong> },
              { key: 'type', label: 'Type' },
              { key: 'source', label: 'Source' },
              { key: 'scanId', label: 'Scan' },
              { key: 'collected', label: 'Collected' },
            ]}
            rows={p.evidences}
            empty="No evidence collected yet."
          />
        )}
      </div>

      <ConfirmScanModal open={confirmOpen} project={p} onClose={() => setConfirmOpen(false)} />
    </>
  );
}
