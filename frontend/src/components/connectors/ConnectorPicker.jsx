import { useEffect, useState } from 'react';
import ProviderLogo from './ProviderLogo';
import { api } from '../../services/api';

const PAGE_SIZE = 48;

/** Search and category filter on top, then a scrollable grid of platforms that are ready to connect. */
export default function ConnectorPicker({ selectedKey, onSelect, header }) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('');
  const [state, setState] = useState({ items: [], total: 0, categories: [], loading: true, error: '' });

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      setState((s) => ({ ...s, loading: true, error: '' }));
      api.getCatalog({ q: query, category, offset: 0, limit: PAGE_SIZE })
        .then((page) => active && setState({ ...page, loading: false, error: '' }))
        .catch((err) => active && setState((s) => ({ ...s, loading: false, error: err.message })));
    }, 200);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, category]);

  const showMore = () => {
    setState((s) => ({ ...s, loading: true }));
    api.getCatalog({ q: query, category, offset: state.items.length, limit: PAGE_SIZE })
      .then((page) => setState((s) => ({ ...s, items: [...s.items, ...page.items], total: page.total, loading: false })))
      .catch((err) => setState((s) => ({ ...s, loading: false, error: err.message })));
  };

  const onScroll = (e) => {
    const el = e.currentTarget;
    const nearBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 120;
    if (nearBottom && !state.loading && state.items.length < state.total) showMore();
  };

  return (
    <div className="lg-picker">
      <div className="lg-picker-head">
        <div className="d-flex gap-2 mb-2">
          <div className="position-relative flex-grow-1">
            <i className="bi bi-search position-absolute text-muted" style={{ left: 12, top: 9 }} />
            <input
              className="form-control"
              style={{ paddingLeft: 36 }}
              placeholder="Search platforms"
              aria-label="Search platforms"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
          <select className="form-select" style={{ maxWidth: 200 }} aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            {state.categories.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        {header}
      </div>

      <div className="lg-picker-list" onScroll={onScroll}>
        <small className="text-muted d-block mb-2">{state.total} platforms ready to connect</small>
        {state.error && <div className="alert alert-danger py-2">{state.error}</div>}

        <div className="row g-2">
          {state.items.map((item) => {
            const selected = item.key === selectedKey;
            return (
              <div className="col-6 col-md-4" key={item.key}>
                <button
                  type="button"
                  className={`lg-provider-card ${selected ? 'is-selected' : ''}`}
                  aria-pressed={selected}
                  onClick={() => onSelect(item)}
                >
                  <span className="d-flex align-items-center gap-2">
                    <ProviderLogo src={item.logo_url} label={item.label} />
                    <span className="fw-semibold text-truncate">{item.label}</span>
                  </span>
                  <small className="text-muted text-truncate">{item.categories[0] ?? item.auth_mode}</small>
                </button>
              </div>
            );
          })}
        </div>

        {!state.loading && !state.error && state.items.length === 0 && (
          <div className="text-center text-muted py-4">No platforms match your search.</div>
        )}
        {state.loading && <div className="text-center text-muted py-3">Loading…</div>}
      </div>
    </div>
  );
}
