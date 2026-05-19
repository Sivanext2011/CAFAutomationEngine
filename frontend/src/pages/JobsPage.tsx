import { useState, useEffect } from 'react';
import { getJobs, getJob } from '../api/client';

export function JobsPage() {
  const [jobs, setJobs] = useState<any[]>([]);
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [expandedJob, setExpandedJob] = useState<any>(null);

  useEffect(() => { loadJobs(); }, []);
  async function loadJobs() { try { const r = await getJobs(); setJobs(r.jobs || []); } catch {} }

  async function toggle(id: string) {
    if (expandedId === id) { setExpandedId(null); return; }
    const r = await getJob(id);
    setExpandedId(id); setExpandedJob(r.job);
  }

  return (
    <div>
      <div className="page-header"><h1>Jobs</h1><button className="btn btn-secondary" onClick={loadJobs}>Refresh</button></div>
      <table className="data-table">
        <thead><tr><th>Time</th><th>Operation</th><th>Status</th><th></th></tr></thead>
        <tbody>
          {jobs.map(j => (
            <>
              <tr key={j.id}>
                <td style={{ fontSize: 11 }}>{new Date(j.created_at).toLocaleString()}</td>
                <td>{j.operation}</td>
                <td><span className={`badge badge-${j.status}`}>{j.status}</span></td>
                <td><button className="btn btn-secondary" style={{ fontSize: 10 }} onClick={() => toggle(j.id)}>{expandedId === j.id ? 'Hide' : 'View'}</button></td>
              </tr>
              {expandedId === j.id && expandedJob && (
                <tr key={`${j.id}-d`}><td colSpan={4} style={{ padding: 0 }}>
                  <div style={{ padding: 10, background: '#0d1b2a', borderTop: '1px solid #0f3460' }}>
                    <p style={{ color: '#90a4ae', fontSize: 11, marginBottom: 4 }}><strong>Command:</strong> {expandedJob.command}</p>
                    <pre style={{ color: '#e0e0e0', fontSize: 11, whiteSpace: 'pre-wrap', margin: 0, maxHeight: 200, overflow: 'auto' }}>{[expandedJob.stdout, expandedJob.stderr].filter(Boolean).join('\n') || 'No output'}</pre>
                  </div>
                </td></tr>
              )}
            </>
          ))}
          {!jobs.length && <tr><td colSpan={4} style={{ textAlign: 'center', color: '#90a4ae' }}>No jobs</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
