import {
  Button,
  Chip,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material'
import { ENVIRONMENTS } from '../constants'

// Rows are flags; each environment column shows the everyone switch and tenant override chips.
export function FlagTable({ flags, busy, onToggle, onRemoveTenant, onEdit, onDelete }) {
  // The env filter narrows the backend response, so show only the environments it returned.
  const environments = ENVIRONMENTS.filter((env) => env in flags[0].environments)

  return (
    // Fills the rest of the panel and scrolls vertically; the header stays visible.
    <TableContainer sx={{ flex: 1, minHeight: 0, overflow: 'auto' }}>
      <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell>Flag</TableCell>
            {environments.map((env) => (
              <TableCell key={env}>{env}</TableCell>
            ))}
            <TableCell align="right" />
          </TableRow>
        </TableHead>
        <TableBody>
          {flags.map((flag) => (
            <TableRow key={flag.key} hover>
              <TableCell sx={{ verticalAlign: 'top', maxWidth: 260, overflowWrap: 'anywhere' }}>
                <Typography variant="body2" component="code" sx={{ fontWeight: 600 }}>
                  {flag.key}
                </Typography>
              </TableCell>

              {environments.map((env) => {
                const { enabled, tenant_overrides: overrides } = flag.environments[env]
                return (
                  <TableCell key={env} sx={{ verticalAlign: 'top' }}>
                    <Stack direction="row" spacing={1} alignItems="center">
                      <Switch
                        size="small"
                        checked={enabled}
                        disabled={busy}
                        onChange={(e) => onToggle(flag, env, e.target.checked)}
                        slotProps={{ input: { 'aria-label': `${flag.key} in ${env} for everyone` } }}
                      />
                      <Typography variant="body2" color="text.secondary">
                        Everyone: {enabled ? 'on' : 'off'}
                      </Typography>
                    </Stack>
                    {Object.keys(overrides).length > 0 && (
                      <Stack direction="row" spacing={0.5} useFlexGap flexWrap="wrap" sx={{ mt: 1 }}>
                        {Object.entries(overrides).map(([tenant, on]) => (
                          <Chip
                            key={tenant}
                            size="small"
                            variant="outlined"
                            color={on ? 'success' : 'default'}
                            label={`${tenant}: ${on ? 'on' : 'off'}`}
                            onDelete={busy ? undefined : () => onRemoveTenant(flag, env, tenant)}
                            title={`Remove the ${tenant} override`}
                          />
                        ))}
                      </Stack>
                    )}
                  </TableCell>
                )
              })}

              <TableCell align="right" sx={{ whiteSpace: 'nowrap', verticalAlign: 'top' }}>
                <Button size="small" disabled={busy} onClick={() => onEdit(flag)}>
                  Edit
                </Button>
                <Button size="small" color="error" disabled={busy} onClick={() => onDelete(flag)}>
                  Delete
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  )
}
