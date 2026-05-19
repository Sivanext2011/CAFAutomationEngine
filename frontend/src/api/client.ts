const BASE = '/api';

async function request<T>(path: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, { credentials: 'include', headers: { 'Content-Type': 'application/json' }, ...opts });
  if (!res.ok) { const e = await res.json().catch(() => ({})); throw new Error(e.detail || res.statusText); }
  return res.json();
}

export const getStatus = () => request<any>('/setup/status');
export const initialize = (data: any) => request<any>('/setup/initialize', { method: 'POST', body: JSON.stringify(data) });
export const login = (data: any) => request<any>('/setup/login', { method: 'POST', body: JSON.stringify(data) });
export const logout = () => request<any>('/setup/logout', { method: 'POST' });
export const getWorkflows = () => request<any>('/workflows');
export const executeWorkflow = (id: string, data: any) => request<any>(`/workflows/${id}/execute`, { method: 'POST', body: JSON.stringify(data) });
export const getUiSchemas = () => request<any>('/ui-schemas');
export const getUiSchema = (id: string) => request<any>(`/ui-schemas/${id}`);
export const getJobs = (limit = 50) => request<any>(`/jobs?limit=${limit}`);
export const getJob = (id: string) => request<any>(`/jobs/${id}`);
export const reloadConfig = () => request<any>('/admin/reload', { method: 'POST' });
