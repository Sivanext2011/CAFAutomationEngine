import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { getUiSchema, executeWorkflow } from '../api/client';
import { DynamicForm } from '../components/DynamicForm';
import { ResultView } from '../components/ResultView';

export function IntegrationPage() {
  const { schemaId } = useParams<{ schemaId: string }>();
  const [schema, setSchema] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [listOutput, setListOutput] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (schemaId) {
      setResult(null);
      setListOutput('');
      setError('');
      getUiSchema(schemaId).then(setSchema).catch(e => setError(e.message));
    }
  }, [schemaId]);

  if (!schema) return <div className="console">{error || 'Loading...'}</div>;

  const workflows = schema.workflows || {};
  const deployWorkflow = workflows.deploy || workflows['add-server'] || workflows['bulk-add'] || workflows.create || workflows['add-dest'] || workflows['update-profile'];
  const listWorkflow = workflows.list || workflows['list-servers'] || workflows['list-realms'] || workflows['list-dest'];

  async function handleDeploy(data: any) {
    if (!deployWorkflow) return;
    setLoading(true); setResult(null); setError('');
    try {
      const r = await executeWorkflow(deployWorkflow, data);
      setResult(r);
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  }

  async function handleList(workflowId: string) {
    setLoading(true); setListOutput(''); setError('');
    try {
      const r = await executeWorkflow(workflowId, {});
      const step = r.steps?.[0];
      if (step?.stdout) setListOutput(step.stdout);
      else if (step?.error) setError(step.error);
      else setListOutput('No data');
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  }

  // Collect all list-type workflows
  const listWorkflows = Object.entries(workflows).filter(([k]) => k.startsWith('list') || k === 'peer-status');

  return (
    <div>
      <div className="page-header">
        <h1>{schema.icon} {schema.name}</h1>
        <span style={{ color: '#90a4ae', fontSize: 12 }}>{schema.description}</span>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {/* List/Query Actions */}
      {listWorkflows.length > 0 && (
        <div style={{ display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap' }}>
          {listWorkflows.map(([key, wfId]) => (
            <button key={key} className="btn btn-secondary" onClick={() => handleList(wfId as string)} disabled={loading}>
              {key.replace(/-/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}
            </button>
          ))}
        </div>
      )}

      {/* List Output */}
      {listOutput && (
        <div style={{ marginBottom: 16 }}>
          {(() => {
            try {
              const parsed = JSON.parse(listOutput);
              if (Array.isArray(parsed) && parsed.length > 0) {
                const keys = Object.keys(parsed[0]).slice(0, 7);
                return (
                  <table className="data-table">
                    <thead><tr>{keys.map(k => <th key={k}>{k}</th>)}</tr></thead>
                    <tbody>
                      {parsed.slice(0, 50).map((row: any, i: number) => (
                        <tr key={i}>{keys.map(k => <td key={k} style={{ fontSize: 11 }}>{typeof row[k] === 'object' ? JSON.stringify(row[k]) : String(row[k] ?? '')}</td>)}</tr>
                      ))}
                    </tbody>
                  </table>
                );
              }
              if (typeof parsed === 'object' && !Array.isArray(parsed)) {
                const entries = Object.entries(parsed);
                if (entries.length > 0 && typeof entries[0][1] === 'object') {
                  const items = entries.map(([k, v]: [string, any]) => ({ _id: k, ...v }));
                  const keys = Object.keys(items[0]).slice(0, 7);
                  return (
                    <table className="data-table">
                      <thead><tr>{keys.map(k => <th key={k}>{k}</th>)}</tr></thead>
                      <tbody>
                        {items.map((row: any, i: number) => (
                          <tr key={i}>{keys.map(k => <td key={k} style={{ fontSize: 11 }}>{typeof row[k] === 'object' ? JSON.stringify(row[k]) : String(row[k] ?? '')}</td>)}</tr>
                        ))}
                      </tbody>
                    </table>
                  );
                }
              }
            } catch { /* not JSON */ }
            return <div className="console" style={{ whiteSpace: 'pre-wrap', maxHeight: 300, overflow: 'auto' }}>{listOutput}</div>;
          })()}
        </div>
      )}

      {/* Deploy Form */}
      {deployWorkflow && (
        <DynamicForm
          fields={schema.fields || []}
          settings={schema.settings}
          onSubmit={handleDeploy}
          submitLabel="Deploy"
          loading={loading}
        />
      )}

      {/* Result */}
      <ResultView result={result} />
    </div>
  );
}
