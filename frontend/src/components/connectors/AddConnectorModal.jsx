import { useState } from 'react';
import Modal from '../common/Modal';
import ConnectorPicker from './ConnectorPicker';
import { api } from '../../services/api';
import { openNangoConnect } from '../../services/nangoConnect';

/** Pick a platform, name it, and connect. Connect happens in the app, through Nango's Connect UI overlay. */
export default function AddConnectorModal({ open, moduleId, onClose, onAdded }) {
  const [picked, setPicked] = useState(null);
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const close = () => {
    setPicked(null);
    setName('');
    setError('');
    onClose();
  };

  const start = async () => {
    setBusy(true);
    setError('');
    const label = name.trim() || picked.label;
    try {
      const { token } = await api.createConnectSession(moduleId, picked.integration_key);
      openNangoConnect({
        token,
        onConnected: async (connectionId) => {
          try {
            await api.registerConnector({ module_id: moduleId, integration: picked.integration_key, connection_id: connectionId, name: label });
            onAdded();
          } catch (err) {
            setError(err.message);
          }
        },
      });
      close();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal open={open} title="Add connector" size="xl" onClose={close}>
      <ConnectorPicker
        selectedKey={picked?.key}
        onSelect={setPicked}
        header={
          <>
            <div className="d-flex gap-2">
              <input
                className="form-control"
                aria-label="Connection name"
                placeholder={picked ? `Name, e.g. Platform team ${picked.label}` : 'Pick a platform below first'}
                value={name}
                maxLength={120}
                onChange={(e) => setName(e.target.value)}
              />
              <button type="button" className="btn btn-primary text-nowrap" onClick={start} disabled={!picked || busy}>
                {busy ? 'Starting…' : picked ? `Connect ${picked.label}` : 'Connect'}
              </button>
            </div>
            {error && <div className="alert alert-danger py-2 mt-2 mb-0">{error}</div>}
          </>
        }
      />
    </Modal>
  );
}
