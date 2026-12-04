import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import StatusBadge from '../components/common/StatusBadge';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import { api } from '../services/api';
import { ROLES } from '../config/roles';

export default function Settings() {
  const { data, loading } = useFetch(api.getUsers);
  if (loading) return <Loader />;

  return (
    <>
      <PageHeader title="Settings" subtitle="Users and roles (admin only)." />
      <div className="lg-card">
        <h2 className="h6 fw-bold mb-2">Users</h2>
        <DataTable
          columns={[
            { key: 'name', label: 'Name', render: (r) => <strong>{r.name}</strong> },
            { key: 'email', label: 'Email' },
            { key: 'role', label: 'Role', render: (r) => ROLES[r.role].label },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
          ]}
          rows={data}
        />
      </div>
    </>
  );
}
