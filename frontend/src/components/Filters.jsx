import { ENVIRONMENTS } from '../constants'

export function Filters({ filters, onChange, onAdd }) {
  const update = (name) => (event) => onChange({ ...filters, [name]: event.target.value })

  return (
    <div className="filters">
      <input
        type="search"
        aria-label="Search flags"
        placeholder="Search by key"
        value={filters.search}
        onChange={update('search')}
      />
      <select aria-label="Environment filter" value={filters.env} onChange={update('env')}>
        <option value="">All environments</option>
        {ENVIRONMENTS.map((env) => (
          <option key={env}>{env}</option>
        ))}
      </select>
      <input
        aria-label="Tenant filter"
        placeholder="Tenant ID"
        value={filters.tenant}
        onChange={update('tenant')}
      />
      <button className="primary" onClick={onAdd}>
        Add flag
      </button>
    </div>
  )
}
