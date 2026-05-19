import { useState } from 'react';

interface FieldDef {
  key: string;
  label: string;
  type: string;
  required?: boolean;
  default?: any;
  placeholder?: string;
  options?: string[];
}

interface Props {
  fields: FieldDef[];
  settings?: FieldDef[];
  onSubmit: (data: any) => void;
  submitLabel?: string;
  loading?: boolean;
}

export function DynamicForm({ fields, settings, onSubmit, submitLabel = 'Execute', loading = false }: Props) {
  const [values, setValues] = useState<Record<string, any>>(() => {
    const init: Record<string, any> = {};
    [...(settings || []), ...fields].forEach(f => { if (f.default !== undefined) init[f.key] = f.default; });
    return init;
  });

  function set(key: string, val: any) { setValues(prev => ({ ...prev, [key]: val })); }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onSubmit(values);
  }

  function renderField(f: FieldDef) {
    const val = values[f.key] ?? '';
    switch (f.type) {
      case 'select':
        return (
          <select value={String(val)} onChange={e => set(f.key, e.target.value)}>
            {(f.options || []).map(o => <option key={o} value={o}>{o}</option>)}
          </select>
        );
      case 'boolean':
        return (
          <select value={String(val)} onChange={e => set(f.key, e.target.value === 'true')}>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        );
      case 'password':
        return <input type="password" value={val} onChange={e => set(f.key, e.target.value)} placeholder={f.placeholder} />;
      case 'textarea':
        return <textarea value={val} onChange={e => set(f.key, e.target.value)} rows={5} style={{ fontFamily: 'monospace', fontSize: 11 }} placeholder={f.placeholder} />;
      default:
        return <input value={val} onChange={e => set(f.key, e.target.value)} placeholder={f.placeholder} required={f.required} />;
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      {settings && settings.length > 0 && (
        <div style={{ padding: 12, border: '1px solid #0f3460', borderRadius: 4, marginBottom: 12 }}>
          <label style={{ color: '#4fc3f7', fontSize: 12, fontWeight: 600 }}>Settings</label>
          <div style={{ display: 'grid', gridTemplateColumns: `repeat(${Math.min(settings.length, 4)}, 1fr)`, gap: 8, marginTop: 8 }}>
            {settings.map(f => (
              <div key={f.key} className="form-group" style={{ margin: 0 }}>
                <label>{f.label}</label>
                {renderField(f)}
              </div>
            ))}
          </div>
        </div>
      )}

      <div style={{ padding: 12, border: '1px solid #0f3460', borderRadius: 4, marginBottom: 12 }}>
        <label style={{ color: '#4fc3f7', fontSize: 12, fontWeight: 600 }}>Input</label>
        <div style={{ display: 'grid', gridTemplateColumns: fields.length > 4 ? '1fr 1fr' : '1fr', gap: 8, marginTop: 8 }}>
          {fields.map(f => (
            <div key={f.key} className="form-group" style={{ margin: 0 }}>
              <label>{f.label}{f.required ? ' *' : ''}</label>
              {renderField(f)}
            </div>
          ))}
        </div>
      </div>

      <button className="btn btn-primary" disabled={loading}>
        {loading ? 'Running...' : submitLabel}
      </button>
    </form>
  );
}
