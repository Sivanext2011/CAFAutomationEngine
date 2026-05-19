import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom';
import { useState, useEffect } from 'react';
import { getUiSchemas, reloadConfig } from './api/client';
import { SetupPage } from './pages/SetupPage';
import { IntegrationPage } from './pages/IntegrationPage';
import { JobsPage } from './pages/JobsPage';

function App() {
  const [schemas, setSchemas] = useState<any[]>([]);

  useEffect(() => { loadSchemas(); }, []);
  async function loadSchemas() {
    try { const r = await getUiSchemas(); setSchemas(r.schemas || []); } catch {}
  }

  async function handleReload() {
    await reloadConfig();
    loadSchemas();
  }

  return (
    <BrowserRouter>
      <div className="app-layout">
        <nav className="sidebar">
          <div className="sidebar-header"><h2>CAF Engine</h2><span style={{ fontSize: 10, color: '#90a4ae' }}>v2.0 config-driven</span></div>
          <ul className="nav-list">
            <li><NavLink to="/setup">⚙ Setup</NavLink></li>
            {schemas.map(s => (
              <li key={s.id}><NavLink to={`/i/${s.id}`}>{s.icon} {s.name}</NavLink></li>
            ))}
            <li><NavLink to="/jobs">📋 Jobs</NavLink></li>
            <li><a href="#" onClick={e => { e.preventDefault(); handleReload(); }} style={{ color: '#ff9800' }}>🔄 Reload Config</a></li>
          </ul>
        </nav>
        <main className="main-content">
          <Routes>
            <Route path="/" element={<SetupPage />} />
            <Route path="/setup" element={<SetupPage />} />
            <Route path="/i/:schemaId" element={<IntegrationPage />} />
            <Route path="/jobs" element={<JobsPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
