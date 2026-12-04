/** tabs: [{ key, label, count? }] */
export default function Tabs({ tabs, active, onChange }) {
  return (
    <ul className="nav nav-tabs lg-tabs mb-3">
      {tabs.map((t) => (
        <li className="nav-item" key={t.key}>
          <button type="button" className={`nav-link ${active === t.key ? 'active' : ''}`} onClick={() => onChange(t.key)}>
            {t.label}{t.count != null && <span className="ms-2 badge badge-soft badge-soft-neutral">{t.count}</span>}
          </button>
        </li>
      ))}
    </ul>
  );
}
