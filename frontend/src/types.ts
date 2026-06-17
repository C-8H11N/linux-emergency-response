export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'

export interface Finding {
  id: string
  module: string
  title: string
  severity: Severity
  summary: string
  evidence: string[]
  recommendation: string
  tags: string[]
  confidence: number
  timestamp: string
}

export interface ModuleResult {
  module: string
  display_name: string
  status: 'pending' | 'running' | 'done' | 'error' | 'unsupported'
  findings: Finding[]
  errors: string[]
  duration_ms?: number
  summary: string
  data: Record<string, any>
}

export interface ScanStatus {
  scan_id: string
  status: 'idle' | 'running' | 'done' | 'cancelled'
  progress: number
  current_module?: string
  started_at?: string
  finished_at?: string
  modules: ModuleResult[]
  findings: Finding[]
}

export interface GuideCategory {
  id: string
  title: string
  description: string
  icon: string
  modules: string[]
  steps: string[]
}

export interface HealthResponse {
  ok: boolean
  app: string
  version: string
  platform: string
  is_linux: boolean
  is_root: boolean
  hostname: string
  ips: string[]
  os_version: string
  threat_intel: {
    enabled: boolean
    mode: string
    api_key_configured: boolean
    external_allowed: boolean
  }
}
