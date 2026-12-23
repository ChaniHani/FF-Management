import { useState } from 'react'
import { DEFAULT_USER } from '../constants'

export function Header({ user, onChangeUser }) {
  const [draft, setDraft] = useState(user)

  function handleSubmit(event) {
    event.preventDefault()
    const name = draft.trim() || DEFAULT_USER
    setDraft(name)
    onChangeUser(name)
  }

  return (
    <header className="header">
      <h1>Feature Flags</h1>
      <form onSubmit={handleSubmit}>
        <span className="muted">
          Signed in as <strong>{user}</strong>
        </span>
        <input
          aria-label="Your name"
          maxLength={64}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
        />
        <button>Switch</button>
      </form>
    </header>
  )
}
