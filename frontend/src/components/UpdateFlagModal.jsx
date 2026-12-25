import { useState } from 'react'
import { Box, Chip, Stack, Switch, TextField, Typography } from '@mui/material'
import { ENVIRONMENTS, PROD, prodConfirmTitle, tenantListError, toList } from '../constants'
import { FormDialog } from './FormDialog'

// Edits every environment of a flag in one compact form: one row per environment.
// Same rule as before: no tenant IDs = the switch is for everyone; with tenant IDs = only them.
// onSave(flag, changes) receives only the environments that changed: [{ env, enabled, tenants }].
export function UpdateFlagModal({ flag, busy, onSave, onClose }) {
  const environments = ENVIRONMENTS.filter((env) => env in flag.environments)
  const [drafts, setDrafts] = useState(() =>
    Object.fromEntries(
      environments.map((env) => [env, { enabled: flag.environments[env].enabled, tenants: '' }]),
    ),
  )

  const updateDraft = (env, patch) =>
    setDrafts((prev) => ({ ...prev, [env]: { ...prev[env], ...patch } }))

  const rows = environments.map((env) => {
    const tenants = toList(drafts[env].tenants)
    const enabled = drafts[env].enabled
    return {
      env,
      enabled,
      tenants,
      error: tenantListError(tenants),
      changed: tenants.length > 0 || enabled !== flag.environments[env].enabled,
    }
  })
  const changes = rows.filter((row) => row.changed)
  const prodChange = changes.find((row) => row.env === PROD)
  const invalid = rows.some((row) => row.error) || changes.length === 0
  const submitLabel =
    changes.length === 0 ? 'Save' : `Save ${changes.length} change${changes.length > 1 ? 's' : ''}`

  return (
    <FormDialog
      title={`Edit ${flag.key}`}
      submitLabel={submitLabel}
      busy={busy}
      invalid={invalid}
      onSubmit={() => onSave(flag, changes.map(({ env, enabled, tenants }) => ({ env, enabled, tenants })))}
      onClose={onClose}
      confirm={
        prodChange
          ? {
              title: prodConfirmTitle(flag.key, prodChange.enabled, prodChange.tenants),
              message: 'Everyone in prod matching this change will see it right away.',
              confirmLabel: 'Change prod',
              color: 'warning',
            }
          : null
      }
    >
      <Typography variant="body2" color="text.secondary">
        Leave tenant IDs empty to switch the whole environment. Add tenant IDs to switch only them.
      </Typography>

      <Stack spacing={1}>
        {rows.map(({ env, enabled, tenants, error, changed }) => {
          const overrides = Object.entries(flag.environments[env].tenant_overrides)
          return (
            <Box
              key={env}
              sx={{
                p: 1.5,
                borderRadius: 2,
                border: 1,
                borderColor: changed ? 'primary.main' : 'divider',
                bgcolor: changed ? 'action.hover' : 'transparent',
                transition: 'border-color 120ms, background-color 120ms',
              }}
            >
              <Stack direction="row" spacing={1.5} alignItems="center">
                <Chip
                  size="small"
                  label={env}
                  color={env === PROD ? 'warning' : 'default'}
                  variant={env === PROD ? 'filled' : 'outlined'}
                  sx={{ width: 76, fontWeight: 600 }}
                />
                <Switch
                  checked={enabled}
                  onChange={(e) => updateDraft(env, { enabled: e.target.checked })}
                  slotProps={{ input: { 'aria-label': `${env} on or off` } }}
                />
                <Typography variant="body2" sx={{ width: 28, fontWeight: 600 }}>
                  {enabled ? 'On' : 'Off'}
                </Typography>
                <TextField
                  size="small"
                  fullWidth
                  placeholder={tenants.length ? '' : 'Everyone (or: acme, globex)'}
                  value={drafts[env].tenants}
                  onChange={(e) => updateDraft(env, { tenants: e.target.value })}
                  error={Boolean(error)}
                  slotProps={{ htmlInput: { 'aria-label': `Tenant IDs for ${env}` } }}
                />
              </Stack>

              {error && (
                <Typography variant="caption" color="error" sx={{ display: 'block', mt: 0.5, ml: 1 }}>
                  {error}
                </Typography>
              )}
              {overrides.length > 0 && (
                <Stack direction="row" spacing={0.5} useFlexGap flexWrap="wrap" sx={{ mt: 1 }}>
                  {overrides.map(([tenant, on]) => (
                    <Chip
                      key={tenant}
                      size="small"
                      variant="outlined"
                      color={on ? 'success' : 'default'}
                      label={`${tenant}: ${on ? 'on' : 'off'}`}
                    />
                  ))}
                </Stack>
              )}
            </Box>
          )
        })}
      </Stack>
    </FormDialog>
  )
}
