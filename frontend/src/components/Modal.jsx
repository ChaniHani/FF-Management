import { useState } from 'react'

export function Modal({ title, submitLabel, onSubmit, onClose, children }) {
  const [error, setError] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    try {
      await onSubmit()
      onClose()
    } catch (err) {
      setError(err.message) // keep the form open and show what went wrong
    }
  }

  return (
    <div className="overlay">
      <form className="modal" onSubmit={handleSubmit}>
        <h2>{title}</h2>
        {children}
        {error && <p className="error">{error}</p>}
        <footer>
          <button type="button" onClick={onClose}>
            Cancel
          </button>
          <button className="primary">{submitLabel}</button>
        </footer>
      </form>
    </div>
  )
}
