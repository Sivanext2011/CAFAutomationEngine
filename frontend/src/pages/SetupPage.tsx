import { useState, useEffect } from 'react';
import { getStatus, initialize, login, logout } from '../api/client';

export function SetupPage() {
  const [status, setStatus] = useState<any>(null);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const [showSetup, setShowSetup] = useState(false);

  const [oam, setOam] = useState('');
  const [beamFqdn, setBeamFqdn] = useState('');
  const [bamFqdn, setBamFqdn] = useState('');
  const [ns, setNs] = useState('caf');
  const [kubeconfig, setKubeconfig] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  useEffect(() => { loadStatus(); }, []);
  async function loadStatus() { try { setStatus(await getStatus()); } catch (e: any) { setError(e.message); } }

  async function handleSetup(e: React.FormEvent) {
    e.preventDefault(); setError(''); setSuccess(''); setLoading(true);
    try {
      await initialize({ oam_site_domain_name: oam, beam_cli_fqdn: beamFqdn || undefined, bam_cli_fqdn: bamFqdn || undefined, namespace: ns, kubeconfig_content: kubeconfig || undefined });
      setSuccess('Cluster setup complete.'); setShowSetup(false); loadStatus();
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault(); setError(''); setSuccess(''); setLoading(true);
    try {
      const r = await login({ username, password });
      if (r.status === 'success') { setSuccess(`Logged in as ${username}`); setPassword(''); loadStatus(); }
      else setError(r.error || 'Login failed');
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  }

  async function handleLogout() { await logout(); setSuccess('Logged out'); loadStatus(); }

  const setupDone = status?.setup_complete;
  const loggedIn = status?.logged_in;

  return (
    <div>
      <div className="page-header">
        <h1>Setup</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <span className={`badge ${setupDone ? 'badge-success' : 'badge-pending'}`}>Cluster: {setupDone ? '✓' : '✗'}</span>
          <span className={`badge ${loggedIn ? 'badge-success' : 'badge-pending'}`}>{loggedIn ? status.username : 'Not logged in'}</span>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      {setupDone && !loggedIn && (
        <div className="form-panel" style={{ maxWidth: 400, marginBottom: 20 }}>
          <h3 style={{ color: '#4fc3f7', marginBottom: 8 }}>Login</h3>
          <p style={{ color: '#90a4ae', fontSize: 11, marginBottom: 12 }}>Credentials are NOT stored.</p>
          <form onSubmit={handleLogin}>
            <div className="form-group"><label>Username *</label><input value={username} onChange={e => setUsername(e.target.value)} required /></div>
            <div className="form-group"><label>Password *</label><input type="password" value={password} onChange={e => setPassword(e.target.value)} required /></div>
            <button className="btn btn-primary" disabled={loading}>{loading ? 'Logging in...' : 'Login'}</button>
          </form>
        </div>
      )}

      {loggedIn && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3 style={{ color: '#8bc34a', marginBottom: 8 }}>✓ Ready — {status.username}</h3>
          <button className="btn btn-secondary" onClick={handleLogout}>Logout</button>
        </div>
      )}

      {setupDone && (
        <div className="card" style={{ marginBottom: 20 }}>
          <table className="data-table">
            <tbody>
              <tr><td>OAM Domain</td><td>{status?.oam_site_domain_name}</td></tr>
              <tr><td>beamctl</td><td>{status?.beamctl_exists ? '✓' : '✗'}</td></tr>
              <tr><td>bamctl</td><td>{status?.bamctl_exists ? '✓' : '✗'}</td></tr>
              <tr><td>kubeconfig</td><td>{status?.kubeconfig_exists ? '✓' : '✗'}</td></tr>
            </tbody>
          </table>
          <button className="btn btn-secondary" onClick={() => setShowSetup(true)} style={{ marginTop: 8 }}>Reconfigure</button>
        </div>
      )}

      {(!setupDone || showSetup) && (
        <div className="form-panel" style={{ maxWidth: 550 }}>
          <h3 style={{ color: '#4fc3f7', marginBottom: 12 }}>Cluster Setup</h3>
          <form onSubmit={handleSetup}>
            <div className="form-group"><label>OAM Domain *</label><input value={oam} onChange={e => setOam(e.target.value)} required placeholder="cluster.operator.com" /></div>
            <div className="form-group"><label>BEAM CLI FQDN</label><input value={beamFqdn} onChange={e => setBeamFqdn(e.target.value)} placeholder={oam ? `eric-bss-beam-cli.${oam}` : ''} /></div>
            <div className="form-group"><label>BAM CLI FQDN</label><input value={bamFqdn} onChange={e => setBamFqdn(e.target.value)} placeholder={oam ? `eric-bss-bam-cli.${oam}` : ''} /></div>
            <div className="form-group"><label>Namespace</label><input value={ns} onChange={e => setNs(e.target.value)} /></div>
            <div className="form-group"><label>Kubeconfig</label><textarea value={kubeconfig} onChange={e => setKubeconfig(e.target.value)} rows={5} style={{ fontFamily: 'monospace', fontSize: 11 }} /></div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button className="btn btn-primary" disabled={loading}>{loading ? 'Setting up...' : 'Setup'}</button>
              {showSetup && <button type="button" className="btn btn-secondary" onClick={() => setShowSetup(false)}>Cancel</button>}
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
