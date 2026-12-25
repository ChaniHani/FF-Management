import { useState } from 'react'
import { FormControlLabel, Stack, Switch, TextField, Typography } from '@mui/material'
import {
  ENVIRONMENTS,
  MAX_NAME_LENGTH,
  PROD,
  flagKeyError,
  prodConfirmTitle,
  tenantListError,
  toList,
} from '../constants'
import { FormDialog } from './FormDialog'

const EMPTY_ENV = { enabled: false, tenants: '' }

export function AddFlagModal({ busy, onCreate, onClose }) {
  const [key, setKey] = useState('')
  const [environments, setEnvironments] = useState({
    dev: EMPTY_ENV,
    staging: EMPTY_ENV,
    prod: EMPTY_ENV,
  })

  const updateEnv = (env, patch) =>
    setEnvironments((prev) => ({ ...prev, [env]: { ...prev[env], ...patch } }))

  const keyError = flagKeyError(key)
  const tenantErrors = Object.fromEntries(
    ENVIRONMENTS.map((env) => [env, tenantListError(toList(environments[env].tenants))]),
  )
  const invalid = Boolean(keyError || Object.values(tenantErrors).some(Boolean))
  const prodTenants = toList(environments[PROD].tenants)
  const prodOn = environments[PROD].enabled

  function submit() {
    const body = {
      key,
      environments: Object.fromEntries(
        ENVIRONMENTS.map((env) => [
          env,
          { enabled: environments[env].enabled, tenants: toList(environments[env].tenants) },
        ]),
      ),
    }
    return onCreate(body)
  }

  return (
    <FormDialog
      title="Add flag"
      submitLabel="Create flag"
      busy={busy}
      invalid={invalid}
      onSubmit={submit}
      onClose={onClose}
      confirm={
        prodOn
          ? {
              title: prodConfirmTitle(key || 'this flag', true, prodTenants),
              message: 'The new flag starts ON in prod, so this takes effect right away.',
              confirmLabel: 'Create and change prod',
              color: 'warning',
            }
          : null
      }
    >
      <TextField
        label="Key"
        autoFocus
        required
        value={key}
        onChange={(e) => setKey(e.target.value)}
        error={Boolean(key && keyError)}
        helperText={key && keyError ? keyError : 'For example: new-checkout'}
        slotProps={{ htmlInput: { maxLength: MAX_NAME_LENGTH, spellCheck: false } }}
      />

      <Typography variant="subtitle2">Starting state per environment</Typography>
      {ENVIRONMENTS.map((env) => (
        <Stack key={env} direction={{ xs: 'column', sm: 'row' }} spacing={1.5}>
          <FormControlLabel
            sx={{ minWidth: 130, mt: 0.5 }}
            label={env}
            control={
              <Switch
                checked={environments[env].enabled}
                onChange={(e) => updateEnv(env, { enabled: e.target.checked })}
              />
            }
          />
          <TextField
            size="small"
            fullWidth
            label={`Tenant IDs for ${env}`}
            placeholder="acme, globex"
            value={environments[env].tenants}
            onChange={(e) => updateEnv(env, { tenants: e.target.value })}
            error={Boolean(tenantErrors[env])}
            helperText={tenantErrors[env] || 'Empty: applies to everyone. Listed: only them.'}
          />
        </Stack>
      ))}
    </FormDialog>
  )
}
