export type ReviewTaskStatus =
  | "pending"
  | "processing"
  | "completed"
  | "failed"
  | "paused"
  | "stopped"

export type MistakeSource = "agent" | "pure_llm" | "liang_adapted_baseline"

export interface ThesisMistake {
  rule_type: string
  location: string
  explanation: string
  suggestion: string
  source: MistakeSource
}

export interface ReviewTaskResult {
  thesis_id: string
  status: ReviewTaskStatus
  result: ThesisMistake[] | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export interface FilterState {
  selectedRuleTypes: string[]
  searchQuery: string
  sortBy: "type" | "count" | "location"
}

export interface AnalysisStats {
  totalMistakes: number
  uniqueRuleTypes: number
  topRuleTypes: Array<{ name: string; count: number }>
  averagePerType: string
}

export interface ChartDataItem {
  name: string
  value: number
}

export interface AnalysisActions {
  onTrigger: () => Promise<void>
  onStop: () => Promise<void>
  onPause: () => Promise<void>
  onDelete: () => Promise<void>
  onBack: () => void
}

export interface AnalysisStatus {
  isTriggering: boolean
  isStopping: boolean
  isPausing: boolean
  isDeleting: boolean
}
