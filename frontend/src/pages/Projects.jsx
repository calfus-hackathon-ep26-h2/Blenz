import { useState } from 'react';
import PageHeader from '../components/common/PageHeader';
import ProjectCard from '../components/common/ProjectCard';
import EmptyState from '../components/common/EmptyState';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { findModule } from '../config/modules';
import { api } from '../services/api';

const STATUSES = ['All', 'Compliant', 'Needs review', 'At risk'];

export default function Projects() {
  const moduleId = useModuleId();
  const module = findModule(moduleId);
  const { data, loading } = useFetch(() => api.getProjects(moduleId), [moduleId]);
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('All');
  if (loading) return <Loader />;

  const header = <PageHeader title="Projects" subtitle="Select a project to view its details and run a scan." />;
  if (data.length === 0) {
    return (
      <>
        {header}
        <EmptyState icon="bi-folder2" title={`No projects in ${module.label} yet`} text="Projects appear here after a connector is set up and a scan runs." />
      </>
    );
  }

  const q = query.trim().toLowerCase();
  const projects = data.filter(
    (p) =>
      (status === 'All' || p.status === status) &&
      (!q || [p.name, p.description, p.owner, ...p.sources].some((v) => v.toLowerCase().includes(q))),
  );

  return (
    <>
      <PageHeader
        title="Projects"
        subtitle="Select a project to view its details and run a scan."
        actions={
          <>
            <div className="relative" style={{ width: 300 }}>
              <i className="bi bi-search text-muted absolute" style={{ left: 12, top: 8 }} />
              <input
                className="form-control"
                style={{ paddingLeft: 36 }}
                placeholder="Search projects…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>
            <select className="form-select" style={{ width: 170 }} value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
              {STATUSES.map((s) => <option key={s} value={s}>{s === 'All' ? 'Status: All' : s}</option>)}
            </select>
          </>
        }
      />

      {projects.length === 0 ? (
        <div className="lg-card text-center text-muted py-5">No projects match your search.</div>
      ) : (
        <div className="row g-4">
          {projects.map((p) => (
            <div className="col-12 col-md-6 col-xl-4" key={p.id}><ProjectCard project={p} /></div>
          ))}
        </div>
      )}
    </>
  );
}
