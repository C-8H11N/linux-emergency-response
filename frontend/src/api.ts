import type { GuideCategory, HealthResponse, ScanStatus } from './types'

async function json<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...init })
  if (!res.ok) throw new Error(await res.text())
  return res.json()
}

export const api = {
  health: () => json<HealthResponse>('/api/health'),
  guide: () => json<{ categories: GuideCategory[]; safe_notice: string }>('/api/guide'),
  startScan: (modules?: string[]) => json<ScanStatus>('/api/scan/start', { method: 'POST', body: JSON.stringify({ modules }) }),
  status: () => json<ScanStatus>('/api/scan/status'),
  cancel: () => json<ScanStatus>('/api/scan/cancel', { method: 'POST' }),
  killProcess: (pid: number, reason: string) => json('/api/processes/kill', { method: 'POST', body: JSON.stringify({ pid, confirm: true, reason }) }),
  downloadReport: () => { window.location.href = '/api/report/html' },
}
