const ICONS = { Jira: 'bi-kanban', Confluence: 'bi-journal-text', AWS: 'bi-cloud', GitHub: 'bi-github' };

/** Small source chips, e.g. [GitHub] [AWS] */
export default function SourceIcons({ sources }) {
  return (
    <div className="flex flex-wrap gap-1">
      {sources.map((s) => (
        <span key={s} className="badge badge-soft badge-soft-neutral">
          <i className={`bi ${ICONS[s]} me-1`} />{s}
        </span>
      ))}
    </div>
  );
}
