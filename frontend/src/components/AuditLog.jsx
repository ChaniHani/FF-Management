function summary({ environment, tenants, details, timestamp }) {
  return [
    environment,
    details.enabled !== undefined && (details.enabled ? 'on' : 'off'),
    tenants.length > 0 && `tenants: ${tenants.join(', ')}`,
    new Date(timestamp).toLocaleString(),
  ]
    .filter(Boolean)
    .join(' · ')
}

export function AuditLog({ entries }) {
  return (
    <aside className="card audit">
      <h2>Audit log</h2>
      {entries.length === 0 && <p className="muted">No activity yet.</p>}
      <ol>
        {entries.map((entry) => (
          <li key={entry.timestamp + entry.flag_key}>
            <p>
              <strong>{entry.actor}</strong> {entry.action} <code>{entry.flag_key}</code>
            </p>
            <small>{summary(entry)}</small>
          </li>
        ))}
      </ol>
    </aside>
  )
}
