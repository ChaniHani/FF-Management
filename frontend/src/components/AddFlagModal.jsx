import { useState } from 'react'
import { ENVIRONMENTS, toList } from '../constants'
import { Modal } from './Modal'
import { Toggle } from './Toggle'

const EMPTY = { enabled: false, tenants: '' }

export function AddFlagModal({ onCreate, onClose }) {
  const [key, setKey] = useState('')
  const [environments, setEnvironments] = useState({ dev: EMPTY, staging: EMPTY, prod: EMPTY })

  const change = (env, field, value) =>
    setEnvironments({ ...environments, [env]: { ...environments[env], [field]: value } })

  function submit() {
    const flag = { key, environments: {} }
    for (const env of ENVIRONMENTS) {
      const { enabled, tenants } = environments[env]
      flag.environments[env] = { enabled, tenants: toList(tenants) }
    }
    return onCreate(flag)
  }

  return (
    <Modal title="Add flag" submitLabel="Create flag" onSubmit={submit} onClose={onClose}>
      <label>
        Key
        <input
          required
          autoFocus
          placeholder="new-checkout"
          value={key}
          onChange={(e) => setKey(e.target.value)}
        />
      </label>

      <fieldset>
        <legend>Status per environment</legend>
        {ENVIRONMENTS.map((env) => (
          <div className="env-row" key={env}>
            <span>{env}</span>
            <Toggle
              label={`Enable in ${env}`}
              checked={environments[env].enabled}
              onChange={(enabled) => change(env, 'enabled', enabled)}
            />
            <input
              aria-label={`Tenant IDs for ${env}`}
              placeholder="Tenant IDs (optional)"
              value={environments[env].tenants}
              onChange={(e) => change(env, 'tenants', e.target.value)}
            />
          </div>
        ))}
        <small>
          No tenant IDs: the switch is for everyone. With tenant IDs (comma separated): the switch is
          only for them.
        </small>
      </fieldset>
    </Modal>
  )
}
