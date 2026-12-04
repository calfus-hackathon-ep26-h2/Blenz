/** columns: [{ key, label, render?(row) }] */
export default function DataTable({ columns, rows, empty = 'Nothing to show yet.' }) {
  return (
    <div className="table-responsive">
      <table className="table lg-table">
        <thead>
          <tr>{columns.map((c) => <th key={c.key}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr><td colSpan={columns.length} className="text-center text-muted py-4">{empty}</td></tr>
          )}
          {rows.map((row) => (
            <tr key={row.id}>
              {columns.map((c) => <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
