import { useState } from 'react';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import StatusBadge from '../components/common/StatusBadge';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { api } from '../services/api';

export default function Reports() {
  const moduleId = useModuleId();
  const { data, loading } = useFetch(() => api.getReports(moduleId), [moduleId]);
  const { data: projects } = useFetch(() => api.getProjects(moduleId), [moduleId]);
  const [project, setProject] = useState('All');
  if (loading) return <Loader />;

  const rows = project === 'All' ? data : data.filter((r) => r.project === 'All projects' || r.project === project);

  return (
    <>
      <PageHeader
        title="Reports"
        subtitle="Generated and scheduled compliance reports."
        actions={
          <select className="form-select" value={project} onChange={(e) => setProject(e.target.value)} aria-label="Project">
            <option value="All">Project: All</option>
            {projects?.map((p) => <option key={p.id}>{p.name}</option>)}
          </select>
        }
      />
      <div className="lg-card">
        <DataTable
          columns={[
            { key: 'name', label: 'Report', render: (r) => <strong>{r.name}</strong> },
            { key: 'project', label: 'Project' },
            { key: 'generatedOn', label: 'Generated' },
            { key: 'format', label: 'Format' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
            { key: 'action', label: '', render: (r) => r.status === 'Ready' && <button className="btn btn-sm btn-outline-primary"><i className="bi bi-download me-1" />Download</button> },
          ]}
          rows={rows}
          empty="No reports yet."
        />
      </div>
    </>
  );
}
