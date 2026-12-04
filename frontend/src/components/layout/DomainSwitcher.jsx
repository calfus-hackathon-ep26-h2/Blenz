import { useState } from 'react';
import { DEFAULT_DOMAIN, DOMAINS } from '../../config/domains';

export default function DomainSwitcher() {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(DEFAULT_DOMAIN);

  return (
    <div className="relative">
      <button type="button" className="lg-domain flex items-center justify-between" onClick={() => setOpen((o) => !o)}>
        <span>
          <small className="d-block text-muted" style={{ fontSize: 11 }}>Compliance domain</small>
          <strong className="text-primary">{active.label}</strong>
        </span>
        <i className="bi bi-chevron-expand text-muted" />
      </button>
      {open && (
        <div className="lg-menu" style={{ left: 0, right: 0 }}>
          {DOMAINS.map((d) => (
            <button key={d.id} type="button" onClick={() => { setActive(d); setOpen(false); }}>
              <i className={`bi ${d.id === active.id ? 'bi-check2 text-primary' : ''}`} style={{ width: 16 }} />
              <span>
                <strong className="d-block">{d.label}</strong>
                <small className="text-muted">{d.description}</small>
              </span>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
