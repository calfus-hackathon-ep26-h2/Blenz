import PageHeader from '../components/common/PageHeader';
import StatCard from '../components/common/StatCard';
import StatusBadge from '../components/common/StatusBadge';
import DataTable from '../components/common/DataTable';
import Loader from '../components/common/Loader';
import useFetch from '../hooks/useFetch';
import useModuleId from '../hooks/useModuleId';
import { findModule } from '../config/modules';
import { api } from '../services/api';

export default function Billing() {
  const moduleId = useModuleId();
  const module = findModule(moduleId);
  const { data, loading } = useFetch(() => api.getBilling(moduleId), [moduleId]);
  if (loading) return <Loader />;

  return (
    <>
      <PageHeader title={`${module.label} billing`} subtitle={`Plan, usage and invoices for ${module.label}.`} />

      <div className="row g-3 mb-4">
        <div className="col-6 col-xl-3"><StatCard label="Plan" value={data.plan} icon="bi-award" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Price" value={<span className="fs-6">{data.price}</span>} icon="bi-currency-dollar" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Seats used" value={data.seats.used} total={data.seats.total || undefined} icon="bi-people" /></div>
        <div className="col-6 col-xl-3"><StatCard label="Scans this month" value={data.scans.used} total={data.scans.total || undefined} icon="bi-activity" /></div>
      </div>

      <div className="lg-card">
        <div className="flex items-center justify-between mb-2">
          <h2 className="h6 fw-bold mb-0">Invoices</h2>
          <small className="text-muted">Renews {data.renewal}</small>
        </div>
        <DataTable
          columns={[
            { key: 'id', label: 'Invoice' },
            { key: 'date', label: 'Date' },
            { key: 'amount', label: 'Amount' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.status} /> },
          ]}
          rows={data.invoices}
          empty="No invoices yet."
        />
      </div>
    </>
  );
}
