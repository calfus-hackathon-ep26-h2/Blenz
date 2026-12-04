import { useState } from 'react';
import { Link } from 'react-router-dom';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { modulePath } from '../config/modules';
import { api } from '../services/api';

const unique = (rows, key) => [...new Set(rows.map((r) => r[key]))];

export default function Evidences() {
  const moduleId = useModuleId();
  const { data, loading } = useFetch(() => api.getEvidences(moduleId), [moduleId]);
  const [project, setProject] = useState('All');
  const [source, setSource] = useState('All');
  if (loading) return <Loader />;

  const rows = data.filter((e) => (project === 'All' || e.project === project) && (source === 'All' || e.source === source));

  const filter = (value, set, all, label) => (
    <select className="form-select" value={value} onChange={(e) => set(e.target.value)} aria-label={label}>
      <option value="All">{label}: All</option>
      {all.map((v) => <option key={v}>{v}</option>)}
    </select>
  );

  return (
    <>
      <PageHeader
        title="Evidences"
        subtitle="Proof collected during scans, linked to findings."
        actions={<>{filter(project, setProject, unique(data, 'project'), 'Project')}{filter(source, setSource, unique(data, 'source'), 'Source')}</>}
      />
      <div className="lg-card">
        <DataTable
          columns={[
            { key: 'id', label: 'ID' },
            { key: 'name', label: 'Evidence', render: (r) => <strong>{r.name}</strong> },
            { key: 'type', label: 'Type' },
            { key: 'source', label: 'Source' },
            { key: 'project', label: 'Project', render: (r) => <Link to={modulePath(moduleId, `projects/${r.projectId}`)}>{r.project}</Link> },
            { key: 'scanId', label: 'Scan' },
            { key: 'finding', label: 'Finding' },
            { key: 'collected', label: 'Collected' },
            { key: 'action', label: '', render: () => (
              <div className="flex gap-1">
                <button className="btn btn-sm btn-outline-primary" title="View"><i className="bi bi-eye" /></button>
                <button className="btn btn-sm btn-outline-primary" title="Download"><i className="bi bi-download" /></button>
              </div>
            ) },
          ]}
          rows={rows}
          empty="No evidence matches these filters."
        />
      </div>
    </>
  );
}
