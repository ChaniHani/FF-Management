import { createTheme } from '@mui/material/styles'

export const theme = createTheme({
  palette: {
    primary: { main: '#4f6f64' },
    background: { default: '#f6f6f3' },
  },
  shape: { borderRadius: 10 },
  typography: {
    fontFamily: "system-ui, -apple-system, 'Segoe UI', sans-serif",
  },
  components: {
    // Every button matches the height of a small text field (40px) and shares one width,
    // so "Switch", "Add flag" and the dialog buttons all line up.
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { height: 40, minWidth: 120, paddingInline: 16, whiteSpace: 'nowrap' },
        sizeSmall: { height: 32, minWidth: 72 },
      },
    },
  },
})
