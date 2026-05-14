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

// ─────────────────────────────────────────────────────────────────────────────
// XLSX export
//
// Output is a workbook with two sheets:
//   1. 標註資料  : one row per detected mistake, plus annotator columns
//                  (TP/FP/NA dropdown, 格式轉換錯誤 mark).
//   2. 統計指標  : pre-built summary tables. Counts use Excel COUNTIFS
//                  referencing the 標註資料 sheet, so Precision / Adjusted
//                  Precision / 不適用比例 update automatically as the
//                  annotator fills in the dropdowns.
//
// Category mapping is taken from thesis/標註.md §七.
// ─────────────────────────────────────────────────────────────────────────────

const SOURCE_LABEL: Record<string, string> = {
  agent: "AGENT",
  pure_llm: "LLM",
}

const CATEGORY_LABELS = {
  one: "類別一：格式與排版",
  two: "類別二：內容結構與完整性",
  three: "類別三：論述邏輯與連貫性",
  four: "類別四：圖文說明與解釋",
  unknown: "未分類",
} as const

const RULE_TO_CATEGORY: Record<string, string> = {
  // 類別一：格式與排版 (11)
  字體格式: CATEGORY_LABELS.one,
  Reference格式: CATEGORY_LABELS.one,
  引用格式: CATEGORY_LABELS.one,
  縮寫與專有名詞規範: CATEGORY_LABELS.one,
  標點符號格式: CATEGORY_LABELS.one,
  表格標號與說明: CATEGORY_LABELS.one,
  表格位置: CATEGORY_LABELS.one,
  數學公式格式: CATEGORY_LABELS.one,
  段落分配: CATEGORY_LABELS.one,
  條列式呈現說明步驟: CATEGORY_LABELS.one,
  目錄編號格式要一致: CATEGORY_LABELS.one,
  // 類別二：內容結構與完整性 (10)
  研究背景規範: CATEGORY_LABELS.two,
  研究動機規範: CATEGORY_LABELS.two,
  問題定義規範: CATEGORY_LABELS.two,
  研究貢獻規範: CATEGORY_LABELS.two,
  說明相關研究的缺點或好處: CATEGORY_LABELS.two,
  解決方案章節要先講動機靈感與大綱: CATEGORY_LABELS.two,
  解決方案的每個子章節開頭要說明設計原因: CATEGORY_LABELS.two,
  實驗設計章節開頭必須說明各實驗目的與差異: CATEGORY_LABELS.two,
  資料集規範: CATEGORY_LABELS.two,
  結論與展望必須交代方法限制與副作用: CATEGORY_LABELS.two,
  // 類別三：論述邏輯與連貫性 (9)
  相關研究要引用論文: CATEGORY_LABELS.three,
  解決方案章節編排要對應流程圖或架構圖: CATEGORY_LABELS.three,
  解決方案流程圖或架構圖要對應問題定義: CATEGORY_LABELS.three,
  解決方案流程圖不包含實驗設計: CATEGORY_LABELS.three,
  提及公式時列出完整公式: CATEGORY_LABELS.three,
  實驗設計要對應問題定義: CATEGORY_LABELS.three,
  實驗呈現的順序: CATEGORY_LABELS.three,
  實驗結果討論與延伸: CATEGORY_LABELS.three,
  說明最具貢獻與效果的關鍵模組: CATEGORY_LABELS.three,
  // 類別四：圖文說明與解釋 (5)
  圖片可讀性: CATEGORY_LABELS.four,
  圖片標號與說明: CATEGORY_LABELS.four,
  完整描述比較對象: CATEGORY_LABELS.four,
  比較執行速度需放上硬體資訊: CATEGORY_LABELS.four,
  實驗設計要提及實驗次數: CATEGORY_LABELS.four,
}

const getCategory = (ruleType: string): string =>
  RULE_TO_CATEGORY[ruleType] ?? CATEGORY_LABELS.unknown

const DATA_SHEET = "標註資料"
const METRICS_SHEET = "統計指標"

// Sheet 1 column layout (1-indexed for Excel formulas):
//   A: 規則名稱     B: 違規位置     C: 說明
//   D: 修改建議     E: 來源         F: 類別
//   G: TP/FP/NA    H: 格式轉換錯誤
const COL = {
  source: "E",
  category: "F",
  annotation: "G",
  conversionError: "H",
} as const

const DATA_HEADERS = [
  "規則名稱",
  "違規位置",
  "說明",
  "修改建議",
  "來源",
  "類別",
  "TP/FP/NA",
  "格式轉換錯誤",
] as const

const DATA_COLUMN_WIDTHS = [24, 28, 60, 60, 8, 22, 12, 14]

const ALL_CATEGORIES = [
  CATEGORY_LABELS.one,
  CATEGORY_LABELS.two,
  CATEGORY_LABELS.three,
  CATEGORY_LABELS.four,
] as const

const ALL_SOURCES = ["AGENT", "LLM"] as const

const ANNOTATION_VALUES = ["TP", "FP", "NA"]
const CONVERSION_ERROR_VALUES = ["", "v"]

// COUNTIFS helpers. ref(col) → "'標註資料'!{col}:{col}".
const ref = (col: string): string => `'${DATA_SHEET}'!${col}:${col}`

// Build a COUNTIFS formula. Each pair is [columnLetter, criteria].
// criteria can be a literal string (will be quoted) or a cell reference
// (already-formatted formula fragment like "A5").
type Criterion = readonly [string, { literal: string } | { cell: string }]
const countifs = (criteria: readonly Criterion[]): string => {
  const parts = criteria.map(([col, c]) => {
    const value = "literal" in c ? `"${c.literal}"` : c.cell
    return `${ref(col)},${value}`
  })
  return `COUNTIFS(${parts.join(",")})`
}

// ─── Workbook builder ────────────────────────────────────────────────────────

interface CoverageStats {
  sageTotal: number
  llmTotal: number
  sageRules: number
  llmRules: number
}

const computeCoverage = (mistakes: ThesisMistake[]): CoverageStats => {
  const sage = mistakes.filter(m => m.source === "agent")
  const llm = mistakes.filter(m => m.source === "pure_llm")
  return {
    sageTotal: sage.length,
    llmTotal: llm.length,
    sageRules: new Set(sage.map(m => m.rule_type)).size,
    llmRules: new Set(llm.map(m => m.rule_type)).size,
  }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const buildDataSheet = (workbook: any, mistakes: ThesisMistake[]): void => {
  const sheet = workbook.addWorksheet(DATA_SHEET, {
    views: [{ state: "frozen", ySplit: 1 }],
  })

  sheet.columns = DATA_HEADERS.map((header, i) => ({
    header,
    width: DATA_COLUMN_WIDTHS[i],
  }))

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const headerRow = sheet.getRow(1) as any
  headerRow.font = { bold: true }
  headerRow.alignment = { vertical: "middle", horizontal: "center" }
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FFEFEFEF" },
  }

  mistakes.forEach(m => {
    sheet.addRow([
      m.rule_type,
      m.location,
      m.explanation,
      m.suggestion,
      SOURCE_LABEL[m.source] ?? m.source,
      getCategory(m.rule_type),
      "",
      "",
    ])
  })

  for (let r = 2; r <= mistakes.length + 1; r++) {
    sheet.getCell(`C${r}`).alignment = { wrapText: true, vertical: "top" }
    sheet.getCell(`D${r}`).alignment = { wrapText: true, vertical: "top" }
  }

  if (mistakes.length > 0) {
    const lastRow = mistakes.length + 1
    sheet.dataValidations.add(`${COL.annotation}2:${COL.annotation}${lastRow}`, {
      type: "list",
      allowBlank: true,
      formulae: [`"${ANNOTATION_VALUES.join(",")}"`],
      showErrorMessage: true,
      errorTitle: "標註值不合法",
      error: "請從下拉選單選擇 TP / FP / NA",
    })
    sheet.dataValidations.add(
      `${COL.conversionError}2:${COL.conversionError}${lastRow}`,
      {
        type: "list",
        allowBlank: true,
        formulae: [`"${CONVERSION_ERROR_VALUES.join(",")}"`],
      },
    )
  }
}

interface SummaryRowSpec {
  category: string | null // null → 整體 (no category filter)
  source: string
}

const SUMMARY_ROWS: readonly SummaryRowSpec[] = [
  ...ALL_CATEGORIES.flatMap(cat => ALL_SOURCES.map(src => ({ category: cat, source: src }))),
  { category: null, source: "AGENT" },
  { category: null, source: "LLM" },
]

const overallLabel = "整體"

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const buildMetricsSheet = (workbook: any, mistakes: ThesisMistake[]): void => {
  const sheet = workbook.addWorksheet(METRICS_SHEET)
  const coverage = computeCoverage(mistakes)

  sheet.columns = [
    { width: 30 },
    { width: 14 },
    { width: 8 },
    { width: 8 },
    { width: 8 },
    { width: 14 },
    { width: 14 },
    { width: 18 },
    { width: 14 },
  ]

  let row = 1
  // ─ Section 1: pre-computed coverage (snapshot at export time)
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const sectionHeader = (text: string): void => {
    const cell = sheet.getCell(`A${row}`)
    cell.value = text
    cell.font = { bold: true, size: 12 }
    sheet.mergeCells(`A${row}:I${row}`)
    row++
  }

  sectionHeader("=== 規則觸發覆蓋率（系統匯出當下統計，不隨標註變動） ===")
  const staticRows: Array<[string, string | number]> = [
    ["SAGE 觸發唯一規則數 |R_SAGE|", coverage.sageRules],
    ["Naive LLM 觸發唯一規則數 |R_Naive|", coverage.llmRules],
    [
      "Rule Coverage (|R_Naive| / |R_SAGE|)",
      coverage.sageRules > 0
        ? Number((coverage.llmRules / coverage.sageRules).toFixed(4))
        : "N/A",
    ],
    ["SAGE 總項目數", coverage.sageTotal],
    ["Naive LLM 總項目數", coverage.llmTotal],
  ]
  staticRows.forEach(([label, value]) => {
    sheet.getCell(`A${row}`).value = label
    sheet.getCell(`B${row}`).value = value
    row++
  })

  row++ // blank spacer

  // ─ Section 2: main summary with live formulas
  sectionHeader("=== 主要指標彙整（公式自動計算，請於『標註資料』填入 TP/FP/NA） ===")

  const headers = [
    "類別",
    "來源",
    "TP",
    "FP",
    "N/A",
    "格式轉換錯誤",
    "Precision",
    "Adjusted Precision",
    "不適用比例",
  ]
  const headerRow = sheet.getRow(row)
  headers.forEach((h, i) => {
    headerRow.getCell(i + 1).value = h
  })
  headerRow.font = { bold: true }
  headerRow.alignment = { horizontal: "center" }
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FFEFEFEF" },
  }
  row++

  SUMMARY_ROWS.forEach(spec => {
    const r = row
    const isOverall = spec.category === null
    sheet.getCell(`A${r}`).value = isOverall ? overallLabel : spec.category!
    sheet.getCell(`B${r}`).value = spec.source

    const buildCriteria = (extra: readonly Criterion[]): readonly Criterion[] => {
      const base: Criterion[] = [[COL.source, { cell: `B${r}` }]]
      if (!isOverall) base.push([COL.category, { cell: `A${r}` }])
      return [...base, ...extra]
    }

    sheet.getCell(`C${r}`).value = {
      formula: countifs(buildCriteria([[COL.annotation, { literal: "TP" }]])),
    }
    sheet.getCell(`D${r}`).value = {
      formula: countifs(buildCriteria([[COL.annotation, { literal: "FP" }]])),
    }
    sheet.getCell(`E${r}`).value = {
      formula: countifs(buildCriteria([[COL.annotation, { literal: "NA" }]])),
    }
    sheet.getCell(`F${r}`).value = {
      formula: countifs(
        buildCriteria([
          [COL.annotation, { literal: "FP" }],
          [COL.conversionError, { literal: "v" }],
        ]),
      ),
    }
    sheet.getCell(`G${r}`).value = {
      formula: `IFERROR(C${r}/(C${r}+D${r}),"")`,
    }
    sheet.getCell(`G${r}`).numFmt = "0.0000"
    sheet.getCell(`H${r}`).value = {
      formula: `IFERROR(C${r}/(C${r}+D${r}-F${r}),"")`,
    }
    sheet.getCell(`H${r}`).numFmt = "0.0000"
    sheet.getCell(`I${r}`).value = {
      formula: `IFERROR(E${r}/(C${r}+D${r}+E${r}),"")`,
    }
    sheet.getCell(`I${r}`).numFmt = "0.0000"

    if (isOverall) {
      sheet.getRow(r).font = { bold: true }
    }
    row++
  })

  row++ // blank
  sectionHeader("=== 指標計算公式說明 ===")
  const formulaNotes: string[] = [
    "Precision = TP / (TP + FP)",
    "Adjusted Precision = TP / (TP + FP − 格式轉換錯誤)  ← 排除前處理誤差",
    "不適用比例 = N/A / (TP + FP + N/A)",
    "格式轉換錯誤：請在標註為 FP 的列上，於『格式轉換錯誤』欄填入 v；屬於格式類規則且錯誤起因於 Markdown 轉換時。",
    "未分類規則（不在 35 條規則清單內）不會計入任何類別小計，但會出現在『整體』列中。",
  ]
  formulaNotes.forEach(text => {
    sheet.getCell(`A${row}`).value = text
    sheet.mergeCells(`A${row}:I${row}`)
    row++
  })
}

export const generateXLSX = async (mistakes: ThesisMistake[]): Promise<Blob> => {
  // Dynamic import keeps ~700KB of exceljs out of the main bundle until
  // the user actually exports.
  const ExcelJSModule = await import("exceljs")
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const ExcelJS: any = (ExcelJSModule as any).default ?? ExcelJSModule
  const workbook = new ExcelJS.Workbook()
  workbook.creator = "SAGE"
  workbook.created = new Date()

  buildDataSheet(workbook, mistakes)
  buildMetricsSheet(workbook, mistakes)

  const buffer = await workbook.xlsx.writeBuffer()
  return new Blob([buffer], {
    type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  })
}

export const downloadBlob = (blob: Blob, filename: string): void => {
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export const exportToXLSX = async (mistakes: ThesisMistake[]): Promise<void> => {
  try {
    const blob = await generateXLSX(mistakes)
    const filename = `thesis-analysis-${new Date().toISOString().split("T")[0]}.xlsx`
    downloadBlob(blob, filename)
    toast.success("Excel 報告匯出成功")
  } catch (error) {
    console.error("[Export XLSX]", error)
    toast.error("Excel 報告匯出失敗")
  }
}
