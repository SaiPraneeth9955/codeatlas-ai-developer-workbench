export type Repository = { id: string; revision: string; files: number; symbols: number }
export type Symbol = { name: string; kind: string; start: number; end: number; doc: string }
export type SourceFile = { path: string; language: string; digest: string; parser: string; symbols: Symbol[] }
export type Edge = { source: string; line: number; kind: string; label: string; target: string | null }
export type Overview = { id: string; revision: string; files: SourceFile[]; relationships: Edge[] }
export type Citation = { path: string; start: number; end: number; symbol: string | null; revision: string }
export type Hit = Citation & { text: string }
export type Source = SourceFile & { text: string; revision: string }
export type Method = 'lexical' | 'semantic' | 'hybrid'
export type Answer = { claims: {text: string; citations: Citation[]}[]; limitation: string; duration_ms: number; model: string }
export type Inference = { model: string; prompt_version: string; duration_ms: number }
export type Plan = { id: string; base: string; task: string; created: string; inference: Inference; evidence: Citation[]; plan: { objective: string; steps: string[]; checks: string[]; risks: string[] } }
export type Run = { status: string; exit_code: number | null; log: string; image?: string }
export type Finding = { path: string; line: number; level: string; rule: string; message: string }
export type Patch = { id: string; plan_id: string; base: string; digest: string; parent: string | null; summary: string; files: Record<string,string>; diff: string; created: string; inference: Inference; decision: { action: string; note: string; at: string } | null; verification: { status: string; findings: Finding[]; baseline: Run; candidate: Run; lint: string } | null }
export type Template = { id: string; family: string | null; parent: string | null; version: number; name: string; category: string; template: string; variables: string[]; model: string; output_schema: object; example: Record<string, string> }
export type TemplateRun = { id: string; template_id: string; created: string; inference: Inference; output: {summary: string; items: string[]}; evidence: Citation[] }
export type Schema = { type: string; name: string; sql: string }
export type Migration = { id: string; proposal: {name: string; operation: string}; risk: string; sql: string[]; inference: Inference | null; verification: {status: string; before: Schema[]; after: Schema[]; rows_before: number; rows_after: number; integrity: boolean; foreign_keys: boolean; rollback_verified: boolean} | null; decision: {approved: boolean} | null }
export type Trial = {id: string; task: string; condition: string; status: string; duration_ms: number; attempts: number; patch: string | null; detail?: string}
export type Study = {id: string; task: string; condition: string; participant: string; created: string; outcome: string | null; elapsed_seconds?: number; candidate_outcome?: string}

export async function api<T>(path: string, payload?: unknown): Promise<T> {
  const request = payload === undefined ? undefined : {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload),
  }
  const response = await fetch('/api' + path, request)
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Request failed (' + response.status + ')')
  }
  return response.json() as Promise<T>
}
export const repoPath = (repository: string) => '/repositories/' + encodeURIComponent(repository)
export const short = (value: string) => value.slice(0, 8)
