import { useCallback, useMemo, useState } from 'react'
import { Alert, Box, Button, Container, LinearProgress, Paper, Snackbar, Stack, Typography } from '@mui/material'
import { api, getUser } from './api/client'
import { AddFlagModal } from './components/AddFlagModal'
import { AuditLog } from './components/AuditLog'
import { ConfirmDialog } from './components/ConfirmDialog'
import { Filters } from './components/Filters'
import { FlagTable } from './components/FlagTable'
import { Header } from './components/Header'
import { UpdateFlagModal } from './components/UpdateFlagModal'
import { PROD, prodConfirmTitle, tenantIdError } from './constants'
import { useDebouncedValue } from './hooks/useDebouncedValue'
import { useLoader } from './hooks/useLoader'

const EMPTY_FILTERS = { search: '', env: '', tenant: '' }

function App() {
  const [user, setUser] = useState(getUser)
  const [filters, setFilters] = useState(EMPTY_FILTERS)
  const [adding, setAdding] = useState(false)
  const [editing, setEditing] = useState(null) // the flag being edited
  const [confirm, setConfirm] = useState(null) // { title, message, confirmLabel, color, run }
  const [busy, setBusy] = useState(false) // a change is in flight: disable actions
  const [toast, setToast] = useState(null) // { id, severity, message }

  // The tenant filter is sent to the backend after a pause in typing; env applies at once.
  // Search by key runs here in the browser: it only serves the dashboard, and the list is small.
  const tenant = useDebouncedValue(filters.tenant.trim())
  const tenantFilter = tenant && !tenantIdError(tenant) ? tenant : '' // invalid IDs are not sent

  const fetchFlags = useCallback(
    (signal) => api.listFlags({ env: filters.env, tenant: tenantFilter }, signal),
    [filters.env, tenantFilter],
  )
  const flagsLoader = useLoader(fetchFlags)
  // Audit does not depend on the filters, so it loads on its own and only reloads after a change.
  const auditLoader = useLoader(api.listAudit)
  const reloadFlags = flagsLoader.reload
  const reloadAudit = auditLoader.reload

  // Runs one change and reloads. Errors are thrown so the caller can show them where they belong.
  async function mutate(action, successMessage) {
    setBusy(true)
    try {
      await action()
      setToast({ id: Date.now(), severity: 'success', message: successMessage })
    } finally {
      setBusy(false)
      reloadFlags()
      reloadAudit()
    }
  }

  // For table buttons: errors go to the snackbar.
  const act = (action, successMessage) =>
    mutate(action, successMessage).catch((err) =>
      setToast({ id: Date.now(), severity: 'error', message: err.message }),
    )

  function changeUser(name) {
    localStorage.setItem('user', name)
    setUser(name)
  }

  function toggle(flag, env, enabled) {
    const run = () =>
      act(
        () => api.updateEnvironment(flag.key, env, { enabled, tenants: [] }),
        `${flag.key} turned ${enabled ? 'on' : 'off'} in ${env} for everyone`,
      )
    if (env === PROD) {
      setConfirm({
        title: prodConfirmTitle(flag.key, enabled, []),
        message: 'Everyone in prod will see this change right away.',
        confirmLabel: 'Change prod',
        color: 'warning',
        run,
      })
    } else {
      run()
    }
  }

  function removeTenant(flag, env, tenant) {
    const prodNote = env === PROD ? ' This changes prod.' : ''
    setConfirm({
      title: `Remove the ${tenant} override?`,
      message: `${tenant} will go back to the everyone setting of ${flag.key} in ${env}.${prodNote}`,
      confirmLabel: 'Remove override',
      color: 'warning',
      run: () =>
        act(() => api.removeTenant(flag.key, env, tenant), `Removed ${tenant} from ${flag.key} in ${env}`),
    })
  }

  function deleteFlag(flag) {
    setConfirm({
      title: `Delete ${flag.key}?`,
      message: 'The flag is removed from every environment, with all its tenant overrides. This cannot be undone.',
      confirmLabel: 'Delete flag',
      color: 'error',
      run: () => act(() => api.deleteFlag(flag.key), `Flag "${flag.key}" deleted`),
    })
  }

  function answerConfirm(ok) {
    const pending = confirm
    setConfirm(null)
    if (ok) pending.run()
  }

  // Errors are thrown so the modal shows them inline and stays open.
  const createFlag = (body) => mutate(() => api.createFlag(body), `Flag "${body.key}" created`)

  // One request per changed environment, using the same endpoint as before.
  const saveFlag = (flag, changes) =>
    mutate(async () => {
      for (const { env, enabled, tenants } of changes) {
        await api.updateEnvironment(flag.key, env, { enabled, tenants })
      }
    }, `Flag "${flag.key}" updated`)

  // The table may hold only the filtered environment, so load the full flag before editing.
  const startEdit = (flag) =>
    api
      .getFlag(flag.key)
      .then(setEditing)
      .catch((err) => setToast({ id: Date.now(), severity: 'error', message: err.message }))

  const { data: loadedFlags, loading, error: flagsError } = flagsLoader
  const search = filters.search.trim().toLowerCase()
  const flags = useMemo(
    () => (search ? loadedFlags.filter((flag) => flag.key.toLowerCase().includes(search)) : loadedFlags),
    [loadedFlags, search],
  )
  const filtersActive = Boolean(filters.search.trim() || filters.env || filters.tenant.trim())

  return (
    // On md+ screens the app fills the window and never scrolls; the table and audit log scroll inside.
    // On small screens the panels stack, so the page scrolls as usual.
    <Container
      maxWidth="lg"
      sx={{ py: 3, display: 'flex', flexDirection: 'column', height: { md: '100vh' } }}
    >
      <Header user={user} onChangeUser={changeUser} />
      {flagsError && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {flagsError}
        </Alert>
      )}

      <Stack
        direction={{ xs: 'column', md: 'row' }}
        spacing={2}
        sx={{ flex: 1, minHeight: 0 }}
      >
        <Paper
          variant="outlined"
          sx={{ flex: 1, minWidth: 0, minHeight: 0, p: 2, display: 'flex', flexDirection: 'column' }}
        >
          <Filters filters={filters} onChange={setFilters} onAdd={() => setAdding(true)} />
          <Box sx={{ height: 4, mb: 1 }}>{loading && <LinearProgress />}</Box>

          {flags.length > 0 && (
            <FlagTable
              flags={flags}
              busy={busy}
              onToggle={toggle}
              onRemoveTenant={removeTenant}
              onEdit={startEdit}
              onDelete={deleteFlag}
            />
          )}
          {!loading && !flagsError && flags.length === 0 && (
            <Box sx={{ textAlign: 'center', py: 5 }}>
              <Typography color="text.secondary">
                {filtersActive ? 'No flags match these filters.' : 'No flags yet. Create one to get started.'}
              </Typography>
              {filtersActive ? (
                <Button sx={{ mt: 2 }} onClick={() => setFilters(EMPTY_FILTERS)}>
                  Clear filters
                </Button>
              ) : (
                <Button sx={{ mt: 2 }} variant="contained" onClick={() => setAdding(true)}>
                  Add flag
                </Button>
              )}
            </Box>
          )}
        </Paper>

        <Box sx={{ width: { xs: '100%', md: 320 }, flexShrink: 0, minHeight: 0, display: 'flex' }}>
          <AuditLog entries={auditLoader.data} error={auditLoader.error} />
        </Box>
      </Stack>

      {adding && (
        <AddFlagModal busy={busy} onCreate={createFlag} onClose={() => setAdding(false)} />
      )}
      {editing && (
        <UpdateFlagModal
          flag={editing}
          busy={busy}
          onSave={saveFlag}
          onClose={() => setEditing(null)}
        />
      )}
      {confirm && (
        <ConfirmDialog
          title={confirm.title}
          message={confirm.message}
          confirmLabel={confirm.confirmLabel}
          color={confirm.color}
          onAnswer={answerConfirm}
        />
      )}
      {toast && (
        <Snackbar
          key={toast.id}
          open
          autoHideDuration={4000}
          anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
          onClose={(_, reason) => reason !== 'clickaway' && setToast(null)}
        >
          <Alert severity={toast.severity} variant="filled" onClose={() => setToast(null)}>
            {toast.message}
          </Alert>
        </Snackbar>
      )}
    </Container>
  )
}

export default App
