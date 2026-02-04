export type AnalysisTaskStatus = "pending" | "processing" | "completed" | "failed"

export interface ThesisMistake {
  rule_type: string
  location: string
  explanation: string
  suggestion: string
}

export interface AnalysisTaskResult {
  thesis_id: string
  status: AnalysisTaskStatus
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
  onDelete: () => Promise<void>
  onBack: () => void
}

export interface AnalysisStatus {
  isTriggering: boolean
  isDeleting: boolean
}
