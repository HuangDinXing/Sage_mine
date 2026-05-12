import { AlertCircle, CheckCircle2, Clock, Info, Loader2, PauseCircle, StopCircle } from "lucide-react"
import { toast } from "sonner"

import type { ThesisMistake, ChartDataItem } from "@/types/analysis"

export type StatusInfo = {
  icon: typeof Clock
  color: string
  bg: string
  label: string
}

export const STATUS_CONFIG: Record<string, StatusInfo> = {
  pending: {
    icon: Clock,
    color: "text-slate-500",
    bg: "bg-slate-500/10",
    label: "Queued",
  },
  processing: {
    icon: Loader2,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
    label: "Analyzing",
  },
  completed: {
    icon: CheckCircle2,
    color: "text-green-500",
    bg: "bg-green-500/10",
    label: "Completed",
  },
  failed: {
    icon: AlertCircle,
    color: "text-red-500",
    bg: "bg-red-500/10",
    label: "Failed",
  },
  paused: {
    icon: PauseCircle,
    color: "text-amber-500",
    bg: "bg-amber-500/10",
    label: "Paused",
  },
  stopped: {
    icon: StopCircle,
    color: "text-slate-500",
    bg: "bg-slate-500/10",
    label: "Stopped",
  },
}

export const getStatusInfo = (status?: string): StatusInfo => {
  if (status && status in STATUS_CONFIG) {
    return STATUS_CONFIG[status as keyof typeof STATUS_CONFIG]
  }

  return {
    icon: Info,
    color: "text-gray-500",
    bg: "bg-gray-500/10",
    label: "Unknown",
  }
}

export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength) + "..."
}

export const calculateRuleTypeDistribution = (mistakes: ThesisMistake[]): ChartDataItem[] => {
  const counts: Record<string, number> = {}
  mistakes.forEach(m => {
    counts[m.rule_type] = (counts[m.rule_type] || 0) + 1
  })
  return Object.entries(counts).map(([name, value]) => ({ name, value }))
}

const escapeCSVField = (field: string): string => {
  return `"${field.replace(/"/g, '""')}"`
}

const SOURCE_LABEL: Record<string, string> = {
  agent: "Agent",
  pure_llm: "LLM",
}

const buildSummarySection = (mistakes: ThesisMistake[]): string => {
  const sageMistakes = mistakes.filter(m => m.source === "agent")
  const llmMistakes = mistakes.filter(m => m.source === "pure_llm")

  const sageRules = new Set(sageMistakes.map(m => m.rule_type))
  const llmRules = new Set(llmMistakes.map(m => m.rule_type))
  const coverage = sageRules.size > 0 ? (llmRules.size / sageRules.size).toFixed(4) : "N/A"

  const ruleCounts: Record<string, { agent: number; pure_llm: number }> = {}
  mistakes.forEach(m => {
    if (!ruleCounts[m.rule_type]) ruleCounts[m.rule_type] = { agent: 0, pure_llm: 0 }
    ruleCounts[m.rule_type][m.source]++
  })

  const lines: string[] = [
    "",
    escapeCSVField("=== Summary ===") + ",,,,,",
    "",
    escapeCSVField("[ Rule Coverage ]") + ",,,,,",
    `${escapeCSVField("SAGE 觸發的唯一規則數 |R_SAGE|")},${escapeCSVField(String(sageRules.size))},,,,`,
    `${escapeCSVField("Naive LLM 觸發的唯一規則數 |R_Naive|")},${escapeCSVField(String(llmRules.size))},,,,`,
    `${escapeCSVField("Rule Coverage (|R_Naive| / |R_SAGE|)")},${escapeCSVField(coverage)},,,,`,
    "",
    escapeCSVField("[ 來源統計 ]") + ",,,,,",
    `${escapeCSVField("SAGE 總項目數")},${escapeCSVField(String(sageMistakes.length))},,,,`,
    `${escapeCSVField("Naive LLM 總項目數")},${escapeCSVField(String(llmMistakes.length))},,,,`,
    "",
    escapeCSVField("[ 每條規則觸發次數 ]") + ",,,,,",
    `${escapeCSVField("Rule Type")},${escapeCSVField("SAGE")},${escapeCSVField("Naive LLM")},${escapeCSVField("Total")},,,`,
    ...Object.entries(ruleCounts).map(([rule, counts]) =>
      [
        escapeCSVField(rule),
        escapeCSVField(String(counts.agent)),
        escapeCSVField(String(counts.pure_llm)),
        escapeCSVField(String(counts.agent + counts.pure_llm)),
        ",,",
      ].join(","),
    ),
  ]

  return lines.join("\n")
}

export const generateCSV = (mistakes: ThesisMistake[]): string => {
  const headers = ["Mistake Type", "Source", "Location", "Description", "Suggestion", "備註"]
  const rows = mistakes.map(m => [
    m.rule_type,
    SOURCE_LABEL[m.source] ?? m.source,
    m.location,
    m.explanation,
    m.suggestion,
    "",
  ])

  const dataSection = [
    headers.join(","),
    ...rows.map(row => row.map(escapeCSVField).join(",")),
  ].join("\n")

  return dataSection + buildSummarySection(mistakes)
}

export const downloadFile = (content: string, filename: string, mimeType: string): void => {
  const blob = new Blob(["\uFEFF" + content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export const exportToCSV = (mistakes: ThesisMistake[]): void => {
  try {
    const csv = generateCSV(mistakes)
    const filename = `thesis-analysis-${new Date().toISOString().split("T")[0]}.csv`
    downloadFile(csv, filename, "text/csv;charset=utf-8;")
    toast.success("CSV file exported successfully")
  } catch (error) {
    console.error("[Export CSV]", error)
    toast.error("Failed to export CSV file")
  }
}
