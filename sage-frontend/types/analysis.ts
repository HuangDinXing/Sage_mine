// 分析任務狀態
export type AnalysisTaskStatus = "pending" | "processing" | "completed" | "failed"

// 論文錯誤項目
export interface ThesisMistake {
  rule_type: string
  location: string
  explanation: string
  suggestion: string
}

// 分析任務結果（匹配後端 AnalysisTaskResult）
export interface AnalysisTaskResult {
  thesis_id: string
  status: AnalysisTaskStatus
  result: ThesisMistake[] | null
  error_message: string | null
  created_at: string
  updated_at: string
}
