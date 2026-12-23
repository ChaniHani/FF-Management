import { useState } from 'react'
import { ENVIRONMENTS, toList } from '../constants'
import { Modal } from './Modal'

export function UpdateFlagModal({ flagKey, initialEnv, onSave, onClose }) {
  const [env, setEnv] = useState(initialEnv)
  const [enabled, setEnabled] = useState(true)
  const [tenants, setTenants] = useState('')

  return (
    <Modal
      title={`Update ${flagKey}`}
      submitLabel="Save"
      onClose={onClose}
      onSubmit={() => onSave(flagKey, env, { enabled, tenants: toList(tenants) })}
    >
      <label>
        Environment
        <select value={env} onChange={(e) => setEnv(e.target.value)}>
          {ENVIRONMENTS.map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </label>

      <label>
        Set to
        <select value={enabled ? 'on' : 'off'} onChange={(e) => setEnabled(e.target.value === 'on')}>
          <option value="on">On</option>
          <option value="off">Off</option>
        </select>
      </label>

      <label>
        Tenant IDs (optional)
        <input
          placeholder="acme, globex"
          value={tenants}
          onChange={(e) => setTenants(e.target.value)}
        />
        <small>Empty = everyone. Comma separated = only these tenants.</small>
      </label>
    </Modal>
  )
}
