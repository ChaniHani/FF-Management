import { useState } from 'react'
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
} from '@mui/material'
import { ConfirmDialog } from './ConfirmDialog'

// Dialog wrapping a form. onSubmit may throw: the error is shown here and the dialog stays
// open. When `confirm` is set ({ title, message, confirmLabel, color }), submit asks first.
export function FormDialog({
  title,
  submitLabel,
  onSubmit,
  onClose,
  busy,
  invalid,
  confirm,
  children,
}) {
  const [submitting, setSubmitting] = useState(false)
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const locked = busy || submitting

  async function submit() {
    setSubmitting(true)
    setError('')
    try {
      await onSubmit()
      onClose()
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (locked || invalid) return
    if (confirm) setAsking(true)
    else submit()
  }

  return (
    <>
      <Dialog open onClose={locked ? undefined : onClose} fullWidth maxWidth="sm">
        <form onSubmit={handleSubmit} noValidate>
          <DialogTitle>{title}</DialogTitle>
          <DialogContent>
            <Stack spacing={2} sx={{ pt: 1 }}>
              {error && <Alert severity="error">{error}</Alert>}
              {children}
            </Stack>
          </DialogContent>
          <DialogActions sx={{ px: 3, pb: 2 }}>
            <Button onClick={onClose} disabled={locked}>
              Cancel
            </Button>
            <Button type="submit" variant="contained" disabled={locked || invalid}>
              {submitLabel}
            </Button>
          </DialogActions>
        </form>
      </Dialog>

      {asking && (
        <ConfirmDialog
          {...confirm}
          onAnswer={(ok) => {
            setAsking(false)
            if (ok) submit()
          }}
        />
      )}
    </>
  )
}
