import { useState } from 'react';
import PageHeader from '../components/common/PageHeader';
import StatusBadge from '../components/common/StatusBadge';
import DataTable from '../components/common/DataTable';
import EmptyState from '../components/common/EmptyState';
import Loader from '../components/common/Loader';
import AddConnectorModal from '../components/connectors/AddConnectorModal';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { useAuth } from '../context/AuthContext';
import ProviderLogo from '../components/connectors/ProviderLogo';
import { api } from '../services/api';

export default function Connectors() {
  const moduleId = useModuleId();
  const { can } = useAuth();
  const canManage = can('manage_integrations');
  const [version, setVersion] = useState(0);
  const [adding, setAdding] = useState(false);
  const [actionError, setActionError] = useState('');
  const { data, loading, error } = useFetch(() => api.getConnectors(moduleId), [moduleId, version]);

  const refresh = () => setVersion((v) => v + 1);

  const remove = async (connector) => {
    if (!window.confirm(`Disconnect "${connector.name}"? Nango will delete the connection.`)) return;
    setActionError('');
    try {
      await api.deleteConnector(connector.id);
      refresh();
    } catch (err) {
      setActionError(err.message);
    }
  };

  if (loading) return <Loader />;

  return (
    <>
      <PageHeader
        title="Connectors"
        subtitle="Systems this module reads evidence from. Connections are made in the app; Nango stores the credentials."
        actions={
          canManage && (
            <button type="button" className="btn btn-primary" onClick={() => setAdding(true)}>
              <i className="bi bi-plus-lg me-1" />Add connector
            </button>
          )
        }
      />

      {error && <div className="alert alert-danger">Could not load connectors: {error.message}</div>}
      {actionError && <div className="alert alert-danger">{actionError}</div>}

      {!error && (
        <div className="lg-card">
          <DataTable
            columns={[
              {
                key: 'name',
                label: 'Name',
                render: (c) => (
                  <div className="flex items-center gap-3">
                    <ProviderLogo src={c.logo_url} label={c.system_label ?? c.integration} />
                    <strong>{c.name}</strong>
                  </div>
                ),
              },
              { key: 'system', label: 'Platform', render: (c) => c.system_label ?? c.integration },
              { key: 'status', label: 'Status', render: (c) => <StatusBadge value={c.status} /> },
              { key: 'added', label: 'Added', render: (c) => new Date(c.created_at).toLocaleDateString() },
              {
                key: 'actions',
                label: '',
                render: (c) => canManage && (
                  <button type="button" className="btn btn-sm btn-outline-danger" onClick={() => remove(c)}>Disconnect</button>
                ),
              },
            ]}
            rows={data ?? []}
            empty={<EmptyState icon="bi-plug" title="No connectors yet" text="Add a system to start collecting evidence." />}
          />
        </div>
      )}

      <AddConnectorModal
        open={adding}
        moduleId={moduleId}
        onClose={() => setAdding(false)}
        onAdded={refresh}
      />
    </>
  );
}
