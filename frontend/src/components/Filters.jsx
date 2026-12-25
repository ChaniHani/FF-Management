import { Button, MenuItem, Stack, TextField } from '@mui/material'
import { ENVIRONMENTS, tenantIdError } from '../constants'

export function Filters({ filters, onChange, onAdd }) {
  const set = (name) => (event) => onChange({ ...filters, [name]: event.target.value })
  const tenantError = filters.tenant ? tenantIdError(filters.tenant) : ''

  return (
    <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5} sx={{ mb: 2 }}>
      <TextField
        size="small"
        type="search"
        label="Search by key"
        value={filters.search}
        onChange={set('search')}
        sx={{ flex: 2 }}
      />
      <TextField
        size="small"
        select
        label="Environment"
        value={filters.env}
        onChange={set('env')}
        sx={{ minWidth: 170 }}
      >
        <MenuItem value="">All environments</MenuItem>
        {ENVIRONMENTS.map((env) => (
          <MenuItem key={env} value={env}>
            {env}
          </MenuItem>
        ))}
      </TextField>
      <TextField
        size="small"
        label="Tenant ID"
        value={filters.tenant}
        onChange={set('tenant')}
        error={Boolean(tenantError)}
        helperText={tenantError || ' '}
        sx={{ flex: 1 }}
      />
      <Button variant="contained" onClick={onAdd} sx={{ flexShrink: 0, alignSelf: 'flex-start' }}>
        Add flag
      </Button>
    </Stack>
  )
}
