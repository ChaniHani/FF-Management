export const ENVIRONMENTS = ['dev', 'staging', 'prod']
export const DEFAULT_USER = 'demo-user'

// "acme, globex" -> ['acme', 'globex']
export const toList = (text) =>
  text
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
