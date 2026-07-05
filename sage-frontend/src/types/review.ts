export type ReviewTaskStatus =
  | "pending"
  | "processing"
  | "completed"
  | "failed"
  | "paused"
  | "stopped"

// "pure_llm" / "liang_adapted_baseline" are legacy sources kept so historical
// results still render; new runs produce "agent" (stable) or "agent_exp" (exp).
export type MistakeSource = "agent" | "agent_exp" | "pure_llm" | "liang_adapted_baseline"

export interface ThesisMistake {
  rule_type: string
  location: string
  explanation: string
  suggestion: string
  source: MistakeSource
}

export interface ModelUsage {
  input_tokens: number
  output_tokens: number
  cache_read_tokens: number
  cost_usd: number | null
}

// Token usage + estimated cost in USD; total_cost_usd is null when any
// involved model has no pricing entry on the backend.
export interface ReviewUsage {
  input_tokens: number
  output_tokens: number
  total_cost_usd: number | null
  by_model: Record<string, ModelUsage>
}

// Rules run concurrently, so completion order is meaningless; progress is a
// plain counter. Null until the backend has planned the rule list.
export interface ReviewProgress {
  rules_total: number
  rules_completed: number
}

export interface ReviewTaskResult {
  thesis_id: string
  status: ReviewTaskStatus
  result: ThesisMistake[] | null
  error_message: string | null
  usage: ReviewUsage | null
  progress: ReviewProgress | null
  created_at: string
  updated_at: string
}

export interface FilterState {
  selectedRuleTypes: string[]
  searchQuery: string
  sortBy: "type" | "count" | "location"
}

export interface ReviewStats {
  totalMistakes: number
  uniqueRuleTypes: number
  topRuleTypes: Array<{ name: string; count: number }>
  averagePerType: string
}

export interface ChartDataItem {
  name: string
  value: number
}

export interface ReviewActions {
  onTrigger: () => Promise<void>
  onStop: () => Promise<void>
  onPause: () => Promise<void>
  onDelete: () => Promise<void>
  onBack: () => void
}

export interface ReviewStatus {
  isTriggering: boolean
  isStopping: boolean
  isPausing: boolean
  isDeleting: boolean
}
