import { useState } from 'react'
import { Button, Stack, TextField, Typography } from '@mui/material'
import { DEFAULT_USER, MAX_NAME_LENGTH } from '../constants'

// The "acting as" name is sent with every request and recorded in the audit log.
export function Header({ user, onChangeUser }) {
  const [draft, setDraft] = useState(user)

  function handleSubmit(event) {
    event.preventDefault()
    const name = draft.trim() || DEFAULT_USER
    setDraft(name)
    onChangeUser(name)
  }

  return (
    <Stack
      component="header"
      direction={{ xs: 'column', sm: 'row' }}
      justifyContent="space-between"
      alignItems={{ xs: 'flex-start', sm: 'center' }}
      spacing={2}
      sx={{ mb: 2 }}
    >
      <Typography variant="h5" component="h1" fontWeight={600}>
        Feature Flags
      </Typography>
      <Stack component="form" direction="row" spacing={1} alignItems="center" onSubmit={handleSubmit}>
        <TextField
          size="small"
          label="Acting as"
          helperText={`Signed in as ${user}`}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          slotProps={{ htmlInput: { maxLength: MAX_NAME_LENGTH } }}
        />
        <Button type="submit" variant="outlined" sx={{ alignSelf: 'flex-start' }}>
          Switch
        </Button>
      </Stack>
    </Stack>
  )
}
