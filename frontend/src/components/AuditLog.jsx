import { Alert, List, ListItem, Paper, Typography } from '@mui/material'
import { actionLabel } from '../constants'

function summary({ environment, enabled, tenants, timestamp }) {
  return [
    environment,
    typeof enabled === 'boolean' && (enabled ? 'on' : 'off'),
    tenants.length > 0 && `tenants: ${tenants.join(', ')}`,
    new Date(timestamp).toLocaleString(),
  ]
    .filter(Boolean)
    .join(' · ')
}

export function AuditLog({ entries, error }) {
  return (
    <Paper variant="outlined" component="aside" sx={{ p: 2, minWidth: 0, flex: 1, overflowY: 'auto' }}>
      <Typography variant="h6" component="h2" gutterBottom>
        Audit log
      </Typography>
      {error && <Alert severity="error">{error}</Alert>}
      {!error && entries.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          No activity yet.
        </Typography>
      )}
      <List disablePadding>
        {entries.map((entry) => (
          <ListItem key={entry.id} divider disableGutters sx={{ display: 'block', py: 1 }}>
            <Typography variant="body2">
              <strong>{entry.actor}</strong> {actionLabel(entry.action)} <code>{entry.flag_key}</code>
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {summary(entry)}
            </Typography>
          </ListItem>
        ))}
      </List>
    </Paper>
  )
}
