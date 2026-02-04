import { AlertCircle, CheckCircle2, Clock, Info, Loader2 } from "lucide-react"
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
    color: "text-blue-500",
    bg: "bg-blue-500/10",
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

export const generateCSV = (mistakes: ThesisMistake[]): string => {
  const headers = ["Mistake Type", "Location", "Description", "Suggestion"]
  const rows = mistakes.map(m => [m.rule_type, m.location, m.explanation, m.suggestion])

  const csvContent = [
    headers.join(","),
    ...rows.map(row => row.map(escapeCSVField).join(",")),
  ].join("\n")

  return csvContent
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
