import { useState } from 'react';
import Modal from './Modal';
import SourceIcons from './SourceIcons';
import { api } from '../../services/api';

/** Double-check before a scan: confirm -> running -> done. */
export default function ConfirmScanModal({ open, project, onClose, onDone }) {
  const [phase, setPhase] = useState('confirm'); // confirm | running | done

  const close = () => {
    if (phase === 'running') return;
    if (phase === 'done') onDone?.();
    setPhase('confirm');
    onClose();
  };

  const run = async () => {
    setPhase('running');
    await api.runScan(project.id);
    setPhase('done');
  };

  const footer = {
    confirm: (
      <>
        <button className="btn btn-outline-secondary" onClick={close}>Cancel</button>
        <button className="btn btn-primary" onClick={run}>Run scan</button>
      </>
    ),
    running: <button className="btn btn-primary" disabled>Scanning…</button>,
    done: <button className="btn btn-primary" onClick={close}>Done</button>,
  }[phase];

  return (
    <Modal open={open} title={phase === 'confirm' ? 'Run scan?' : 'Scan'} onClose={close} footer={footer}>
      {phase === 'confirm' && (
        <>
          <p>Are you sure you want to run a compliance scan on <strong>{project.name}</strong>?</p>
          <div className="small text-muted mb-1">Sources that will be scanned</div>
          <SourceIcons sources={project.sources} />
        </>
      )}
      {phase === 'running' && (
        <div className="text-center py-3">
          <div className="spinner-border text-primary mb-2" />
          <p className="mb-0">Scanning {project.name}…</p>
        </div>
      )}
      {phase === 'done' && (
        <div className="text-center py-3">
          <i className="bi bi-check-circle text-success fs-1" />
          <p className="mb-0 mt-2">Scan completed for <strong>{project.name}</strong> (mock result).</p>
        </div>
      )}
    </Modal>
  );
}
