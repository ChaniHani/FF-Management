import { ENVIRONMENTS } from '../constants'
import { Toggle } from './Toggle'

export function FlagTable({ flags, onToggle, onRemoveTenant, onEdit, onDelete }) {
  // Show only the environments the backend returned (the env filter narrows them).
  const environments = ENVIRONMENTS.filter((env) => env in flags[0].environments)

  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Flag</th>
            {environments.map((env) => (
              <th key={env}>{env}</th>
            ))}
            <th />
          </tr>
        </thead>
        <tbody>
          {flags.map((flag) => (
            <tr key={flag.key}>
              <td>
                <code>{flag.key}</code>
              </td>
              {environments.map((env) => (
                <td key={env}>
                  <div className="everyone">
                    <Toggle
                      label={`${flag.key} in ${env} for everyone`}
                      checked={flag.environments[env].enabled}
                      onChange={(enabled) => onToggle(flag.key, env, enabled)}
                    />
                    <small>Everyone: {flag.environments[env].enabled ? 'on' : 'off'}</small>
                  </div>
                  {Object.entries(flag.environments[env].tenant_overrides).map(([tenant, on]) => (
                    <span className={on ? 'chip on' : 'chip'} key={tenant}>
                      {tenant}: {on ? 'on' : 'off'}
                      <button
                        aria-label={`Remove ${tenant} from ${flag.key} in ${env}`}
                        onClick={() => onRemoveTenant(flag.key, env, tenant)}
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </td>
              ))}
              <td className="row-actions">
                <button onClick={() => onEdit(flag.key)}>Edit</button>
                <button onClick={() => onDelete(flag.key)}>Delete</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
