import { useEffect, useState } from 'react'
import { api, getUser } from './api/client'
import { AddFlagModal } from './components/AddFlagModal'
import { AuditLog } from './components/AuditLog'
import { Filters } from './components/Filters'
import { FlagTable } from './components/FlagTable'
import { Header } from './components/Header'
import { UpdateFlagModal } from './components/UpdateFlagModal'

function App() {
  const [user, setUser] = useState(getUser)
  const [filters, setFilters] = useState({ search: '', env: '', tenant: '' })
  const [flags, setFlags] = useState([])
  const [audit, setAudit] = useState([])
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0) // bump it to reload the data
  const [adding, setAdding] = useState(false)
  const [editing, setEditing] = useState(null) // key of the flag being edited

  // Load from the backend on start, when a filter changes, and after every change.
  useEffect(() => {
    async function load() {
      try {
        setFlags(await api.listFlags(filters))
        setAudit(await api.listAudit())
        setError('')
      } catch (err) {
        setError(err.message)
      }
    }
    load()
  }, [filters, version])

  // Call the API, then reload.
  async function change(action) {
    await action()
    setVersion((v) => v + 1)
  }

  // For buttons outside a modal: show the error on the page.
  const click = (action) => change(action).catch((err) => setError(err.message))

  function changeUser(name) {
    localStorage.setItem('user', name)
    setUser(name)
  }

  function deleteFlag(key) {
    if (window.confirm(`Delete "${key}" from all environments?`)) {
      click(() => api.deleteFlag(key))
    }
  }

  return (
    <div className="page">
      <Header user={user} onChangeUser={changeUser} />
      {error && <p className="error">{error}</p>}

      <div className="layout">
        <main className="card">
          <Filters filters={filters} onChange={setFilters} onAdd={() => setAdding(true)} />
          {flags.length === 0 ? (
            <p className="empty muted">No flags to show.</p>
          ) : (
            <FlagTable
              flags={flags}
              onToggle={(key, env, enabled) =>
                click(() => api.updateFlag(key, env, { enabled, tenants: [] }))
              }
              onRemoveTenant={(key, env, tenant) =>
                click(() => api.removeTenant(key, env, tenant))
              }
              onEdit={setEditing}
              onDelete={deleteFlag}
            />
          )}
        </main>
        <AuditLog entries={audit} />
      </div>

      {adding && (
        <AddFlagModal
          onClose={() => setAdding(false)}
          onCreate={(flag) => change(() => api.createFlag(flag))}
        />
      )}
      {editing && (
        <UpdateFlagModal
          flagKey={editing}
          initialEnv={filters.env || 'dev'}
          onClose={() => setEditing(null)}
          onSave={(key, env, status) => change(() => api.updateFlag(key, env, status))}
        />
      )}
    </div>
  )
}

export default App
