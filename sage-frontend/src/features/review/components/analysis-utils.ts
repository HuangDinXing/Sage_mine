import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Info,
  Loader2,
  PauseCircle,
  StopCircle,
} from "lucide-react"
import { toast } from "sonner"

import type { ThesisMistake, ChartDataItem } from "@/types/analysis"

// Every computed lookup in this module indexes a controlled Record / fixed
// array (config maps, rule-order indexes, column letters) by a derived key,
// never untrusted input.
/* eslint-disable security/detect-object-injection */

const ASCII_UPPERCASE_A = 65

// ─────────────────────────────────────────────────────────────────────────────
// Minimal ExcelJS surface
//
// We avoid `any` and stay decoupled from exceljs's bundled types (which are
// not always shipped reliably). Only the methods we actually use are typed.
// ─────────────────────────────────────────────────────────────────────────────

type CellStyle = {
  bold?: boolean
  size?: number
}

type Alignment = {
  vertical?: "top" | "middle" | "bottom"
  horizontal?: "left" | "center" | "right"
  wrapText?: boolean
}

type Fill = {
  type: "pattern"
  pattern: "solid"
  fgColor: { argb: string }
}

type CellLike = {
  value: unknown
  font?: CellStyle
  alignment?: Alignment
  fill?: Fill
  numFmt?: string
  dataValidation?: DataValidationOptions
}

type RowLike = {
  font?: CellStyle
  alignment?: Alignment
  fill?: Fill
  getCell: (col: number) => CellLike
}

type DataValidationOptions = {
  type: "list"
  allowBlank?: boolean
  formulae: string[]
  showErrorMessage?: boolean
  // "stop" blocks invalid entries (what we want); "warning"/"information" let
  // the user override. ExcelJS's default isn't always reliably "stop" across
  // versions, so set this explicitly when blocking matters.
  errorStyle?: "stop" | "warning" | "information"
  errorTitle?: string
  error?: string
}

type ColumnDef = {
  header?: string
  width?: number
}

type WorksheetLike = {
  columns: ColumnDef[]
  getCell: (addr: string) => CellLike
  getRow: (n: number) => RowLike
  mergeCells: (range: string) => void
  addRow: (values: unknown[]) => void
  dataValidations: { add: (range: string, opts: DataValidationOptions) => void }
}

type WorksheetOptions = {
  views?: Array<{ state: "frozen"; ySplit: number }>
}

type WorkbookLike = {
  creator: string
  created: Date
  addWorksheet: (name: string, opts?: WorksheetOptions) => WorksheetLike
  xlsx: { writeBuffer: () => Promise<ArrayBuffer> }
}

type ExcelJSModule = {
  Workbook: new () => WorkbookLike
}

// Lazy-loaded singleton: avoids re-importing exceljs on every export call.
// `??=` (ES2021 logical-assignment) caches the in-flight Promise so concurrent
// exports share one network round-trip.
let excelJSPromise: Promise<ExcelJSModule> | null = null
const getExcelJS = async (): Promise<ExcelJSModule> =>
  await (excelJSPromise ??= import("exceljs").then(
    // exceljs is CJS; with esModuleInterop, `.default` is the namespace.
    // Fall back to the module itself when no default is present.
    // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- exceljs is CJS and ships no reliable types; interop shape is asserted manually
    (m) => (m as unknown as { default?: ExcelJSModule }).default ?? (m as unknown as ExcelJSModule)
  ))

export type StatusInfo = {
  icon: typeof Clock
  color: string
  bg: string
  /** Translation key in the `analysis` namespace — resolve with t(labelKey) in components. */
  labelKey: string
}

export const STATUS_CONFIG: Record<string, StatusInfo> = {
  pending: {
    icon: Clock,
    color: "text-slate-500",
    bg: "bg-slate-500/10",
    labelKey: "status.queued",
  },
  processing: {
    icon: Loader2,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
    labelKey: "status.analyzing",
  },
  completed: {
    icon: CheckCircle2,
    color: "text-green-500",
    bg: "bg-green-500/10",
    labelKey: "status.completed",
  },
  failed: {
    icon: AlertCircle,
    color: "text-red-500",
    bg: "bg-red-500/10",
    labelKey: "status.failed",
  },
  paused: {
    icon: PauseCircle,
    color: "text-amber-500",
    bg: "bg-amber-500/10",
    labelKey: "status.paused",
  },
  stopped: {
    icon: StopCircle,
    color: "text-slate-500",
    bg: "bg-slate-500/10",
    labelKey: "status.stopped",
  },
}

export const getStatusInfo = (status?: string): StatusInfo => {
  if (status != null && status in STATUS_CONFIG) {
    return STATUS_CONFIG[status]
  }

  return {
    icon: Info,
    color: "text-gray-500",
    bg: "bg-gray-500/10",
    labelKey: "status.unknown",
  }
}

export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text
  return `${text.slice(0, maxLength)}...`
}

export const calculateRuleTypeDistribution = (mistakes: ThesisMistake[]): ChartDataItem[] =>
  Object.entries(Object.groupBy(mistakes, (m) => m.rule_type)).map(([name, items]) => ({
    name,
    value: items?.length ?? 0,
  }))

// ─────────────────────────────────────────────────────────────────────────────
// XLSX export
//
// Output is a workbook with two sheets:
//   1. 標註資料  : one row per detected mistake, plus annotator columns
//                  (TP/FP/NA dropdown, 格式轉換錯誤 mark).
//   2. 統計指標  : a single QC summary table (category × source + overall) so the
//                  reviewer can eyeball whether an annotation looks sane. Counts use
//                  Excel COUNTIFS over the 標註資料 sheet, updating live as dropdowns
//                  are filled.
//
// The 統計指標 sheet is a self-check only — NO downstream tool reads it. The
// paper's final metrics (TP Count, Macro Precision, §4.3.4 attribution) are
// computed by thesis/4-experiment/scripts/compute_metrics.py from the 標註資料
// sheet. The 精確率 column here is a quick pooled TP/(TP+FP), not the thesis Macro.
//
// Category mapping mirrors thesis/4-experiment/scripts/_rule_taxonomy.py
// (3-category canonical scheme; source of truth thesis/8-appendix/rules.md).
// ─────────────────────────────────────────────────────────────────────────────

const LIANG_ADAPTED = "LIANG-ADAPTED"

const SOURCE_LABEL: Record<string, string> = {
  agent: "AGENT",
  pure_llm: "LLM",
  liang_adapted_baseline: LIANG_ADAPTED,
}

// 3-category canonical scheme — mirrors thesis/4-experiment/scripts/_rule_taxonomy.py
// (source of truth: thesis/8-appendix/rules.md §B.1). Must match the aggregation
// pipeline so this workbook's per-category self-check lines up with outline
// §4.3.3 / §4.4.3. Do NOT diverge from _rule_taxonomy.py.
const CATEGORY_LABELS = {
  one: "類別一：格式規範",
  two: "類別二：論述完整性",
  three: "類別三：結構一致性",
  unknown: "未分類",
} as const

const RULE_TO_CATEGORY = {
  // 類別一：格式規範 (13)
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
  圖片標號與說明: CATEGORY_LABELS.one,
  圖片可讀性: CATEGORY_LABELS.one,
  // 類別二：論述完整性 (14)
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
  完整描述比較對象: CATEGORY_LABELS.two,
  比較執行速度需放上硬體資訊: CATEGORY_LABELS.two,
  實驗設計要提及實驗次數: CATEGORY_LABELS.two,
  說明最具貢獻與效果的關鍵模組: CATEGORY_LABELS.two,
  // 類別三：結構一致性 (8)
  相關研究要引用論文: CATEGORY_LABELS.three,
  解決方案章節編排要對應流程圖或架構圖: CATEGORY_LABELS.three,
  解決方案流程圖或架構圖要對應問題定義: CATEGORY_LABELS.three,
  解決方案流程圖不包含實驗設計: CATEGORY_LABELS.three,
  提及公式時列出完整公式: CATEGORY_LABELS.three,
  實驗設計要對應問題定義: CATEGORY_LABELS.three,
  實驗呈現的順序: CATEGORY_LABELS.three,
  實驗結果討論與延伸: CATEGORY_LABELS.three,
} as const satisfies Record<string, string>

// Literal-union of all 35 rule names; useful for compile-time typo detection
// when consumers wire up rule-specific behavior.
export type RuleName = keyof typeof RULE_TO_CATEGORY

// Backend may emit rule_type strings outside the 35-rule list (legacy rules,
// experimental rules); accept any string but fall back to "未分類".
const getCategory = (ruleType: string): string =>
  (RULE_TO_CATEGORY as Record<string, string>)[ruleType] ?? CATEGORY_LABELS.unknown

// All 35 rules in canonical order — insertion order of RULE_TO_CATEGORY mirrors
// _rule_taxonomy.py (類別一 13 → 二 14 → 三 8).
// eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- keys of RULE_TO_CATEGORY are exactly RuleName by construction
const ALL_RULES = Object.keys(RULE_TO_CATEGORY) as RuleName[]

// Index lookups for stable sorting of detected mistakes in Sheet 1. Anchored
// to rules.md so reviewers always see the same rule sequence regardless of
// the backend's emission order.
const RULE_ORDER_INDEX: Record<string, number> = Object.fromEntries(
  ALL_RULES.map((name, i) => [name, i])
)
const UNKNOWN_RULE_INDEX = ALL_RULES.length // rules outside the 35-list sink to the end

const DATA_SHEET = "標註資料"
const METRICS_SHEET = "統計指標"

// Sheet 1 (標註資料) column schema — single source of truth.
// Column letters are derived from order via String.fromCharCode, so reordering
// here automatically updates COL, DATA_HEADERS and DATA_COLUMN_WIDTHS.
const DATA_COLUMNS = [
  { key: "ruleType", header: "規則名稱", width: 24 },
  { key: "location", header: "違規位置", width: 28 },
  { key: "explanation", header: "說明", width: 60 },
  { key: "suggestion", header: "修改建議", width: 60 },
  { key: "source", header: "來源", width: 8 },
  { key: "category", header: "類別", width: 22 },
  { key: "annotation", header: "TP/FP/NA", width: 12 },
  { key: "conversionError", header: "格式轉換錯誤", width: 14 },
] as const

type DataColumnKey = (typeof DATA_COLUMNS)[number]["key"]

// eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion -- entries are derived from DATA_COLUMNS keys, so the record covers every DataColumnKey
const COL = Object.fromEntries(
  DATA_COLUMNS.map((c, i) => [c.key, String.fromCharCode(ASCII_UPPERCASE_A + i)])
) as Record<DataColumnKey, string>

const DATA_HEADERS = DATA_COLUMNS.map((c) => c.header)
const DATA_COLUMN_WIDTHS = DATA_COLUMNS.map((c) => c.width)

const ALL_CATEGORIES = [CATEGORY_LABELS.one, CATEGORY_LABELS.two, CATEGORY_LABELS.three] as const

const ALL_SOURCES = ["AGENT", "LLM", LIANG_ADAPTED] as const

const SOURCE_ORDER_INDEX: Record<string, number> = Object.fromEntries(
  ALL_SOURCES.map((s, i) => [s, i])
)
const UNKNOWN_SOURCE_INDEX = ALL_SOURCES.length

// Sentinel for the H column when "格式轉換錯誤" doesn't apply. Only AGENT goes
// through the PDF→Markdown pipeline; LLM and Liang-adapted baselines read PDF
// directly via multimodal, so the conversion-error mark is structurally
// inapplicable for them (see outline §4.1.3 / §5.3).
const NOT_APPLICABLE = "—"

// Only AGENT (Sage) consumes the PDF→Markdown conversion artifact; all other
// sources read PDF directly via multimodal, so 格式轉換錯誤 cannot occur there.
// Source-label predicate (not raw value) so callers can stay in label space.
const isPdfMarkdownPipeline = (sourceLabel: string): boolean => sourceLabel === "AGENT"

const toSourceLabel = (rawSource: string): string => SOURCE_LABEL[rawSource] ?? rawSource

// Stable-sort comparator: primary key = rule's position in rules.md, secondary
// = source (AGENT before LLM). Used by Sheet 1 so reviewers always see the
// 35-rule sequence regardless of the backend's emission order.
const compareMistakes = (a: ThesisMistake, b: ThesisMistake): number => {
  const ra = RULE_ORDER_INDEX[a.rule_type] ?? UNKNOWN_RULE_INDEX
  const rb = RULE_ORDER_INDEX[b.rule_type] ?? UNKNOWN_RULE_INDEX
  if (ra !== rb) return ra - rb

  const sa = SOURCE_ORDER_INDEX[toSourceLabel(a.source)] ?? UNKNOWN_SOURCE_INDEX
  const sb = SOURCE_ORDER_INDEX[toSourceLabel(b.source)] ?? UNKNOWN_SOURCE_INDEX
  return sa - sb
}

const ANNOTATION_VALUES = ["TP", "FP", "NA"]
const CONVERSION_ERROR_VALUES = ["", "v"]

// COUNTIFS helpers. ref(col) → "'標註資料'!{col}:{col}".
const ref = (col: string): string => `'${DATA_SHEET}'!${col}:${col}`

// Tagged discriminated union — narrowing via `kind` is more idiomatic than
// `"literal" in c` and works better with IDE refactoring / autocomplete.
type CriterionValue = { kind: "literal"; value: string } | { kind: "cell"; ref: string }

const lit = (value: string): CriterionValue => ({ kind: "literal", value })
const cellRef = (cellAddr: string): CriterionValue => ({ kind: "cell", ref: cellAddr })

type Criterion = { readonly col: string; readonly value: CriterionValue }

const countifs = (criteria: readonly Criterion[]): string => {
  const parts = criteria.map(({ col, value }) => {
    const v = value.kind === "literal" ? `"${value.value}"` : value.ref
    return `${ref(col)},${v}`
  })
  return `COUNTIFS(${parts.join(",")})`
}

// ─── Workbook builder ────────────────────────────────────────────────────────

// Per-row data validations for the 標註資料 sheet. Extracted from buildDataSheet
// to keep that builder small; see comments inline for the AGENT vs others split.
const applyDataValidations = (sheet: WorksheetLike, sorted: ThesisMistake[]): void => {
  if (sorted.length === 0) {
    return
  }
  const lastRow = sorted.length + 1

  // TP/FP/NA dropdown is identical across all rows — one range validation.
  // Explicit errorStyle: "stop" so Excel blocks typed-in invalid values
  // rather than warning + accepting.
  sheet.dataValidations.add(`${COL.annotation}2:${COL.annotation}${lastRow}`, {
    type: "list",
    allowBlank: true,
    formulae: [`"${ANNOTATION_VALUES.join(",")}"`],
    showErrorMessage: true,
    errorStyle: "stop",
    errorTitle: "標註值不合法",
    error: "請從下拉選單選擇 TP / FP / NA",
  })

  // 格式轉換錯誤 dropdown differs by source — write per-cell via
  // `cell.dataValidation =` (ExcelJS's idiomatic per-cell API; the
  // `dataValidations.add(range, ...)` form is unreliable when many
  // single-cell ranges overlap during serialization).
  //   - AGENT rows: dropdown ("", "v") — annotator may mark FPs caused
  //     by PDF→Markdown conversion artifacts.
  //   - LLM / LIANG-ADAPTED rows: dropdown locked to "—" only with stop-style
  //     error so the cell genuinely cannot accept "v" or anything else.
  for (const [i, m] of sorted.entries()) {
    const rowIndex = i + 2 // i=0 → row 2 (row 1 is header)
    const cell = sheet.getCell(`${COL.conversionError}${rowIndex}`)
    const isAgent = isPdfMarkdownPipeline(toSourceLabel(m.source))

    cell.dataValidation = isAgent
      ? {
          type: "list",
          allowBlank: true,
          formulae: [`"${CONVERSION_ERROR_VALUES.join(",")}"`],
          showErrorMessage: true,
          errorStyle: "stop",
          errorTitle: "標記不合法",
          error: "請從下拉選單選擇空白或 v",
        }
      : {
          type: "list",
          allowBlank: false,
          formulae: [`"${NOT_APPLICABLE}"`],
          showErrorMessage: true,
          errorStyle: "stop",
          errorTitle: "此欄僅適用於 AGENT (Sage)",
          error:
            "LLM / Liang-adapted Baseline 皆走 PDF multimodal 介面，不經 PDF→Markdown 轉換，故格式轉換錯誤標記不適用（詳 outline §4.1.3 / §5.3）。",
        }
  }
}

const buildDataSheet = (workbook: WorkbookLike, mistakes: ThesisMistake[]): void => {
  const sheet = workbook.addWorksheet(DATA_SHEET, {
    views: [{ state: "frozen", ySplit: 1 }],
  })

  sheet.columns = DATA_HEADERS.map((header, i) => ({
    header,
    width: DATA_COLUMN_WIDTHS[i],
  }))

  const headerRow = sheet.getRow(1)
  headerRow.font = { bold: true }
  headerRow.alignment = { vertical: "middle", horizontal: "center" }
  headerRow.fill = {
    type: "pattern",
    pattern: "solid",
    fgColor: { argb: "FFEFEFEF" },
  }

  // Sort mistakes by canonical rules.md order (then AGENT before LLM) so
  // reviewers always see the same rule sequence. Stable sort preserves the
  // backend's relative order for duplicate (rule, source) pairs.
  const sorted = [...mistakes].sort(compareMistakes)

  for (const m of sorted) {
    const sourceLabel = toSourceLabel(m.source)
    // Only AGENT goes through PDF→Markdown; LLM and Liang-adapted baselines
    // bypass conversion, so the 格式轉換錯誤 cell is structurally inapplicable
    // for them — pre-fill with "—" and lock via per-row data validation below.
    const conversionInitial = isPdfMarkdownPipeline(sourceLabel) ? "" : NOT_APPLICABLE
    sheet.addRow([
      m.rule_type,
      m.location,
      m.explanation,
      m.suggestion,
      sourceLabel,
      getCategory(m.rule_type),
      "",
      conversionInitial,
    ])
  }

  for (let r = 2; r <= sorted.length + 1; r++) {
    sheet.getCell(`C${r}`).alignment = { wrapText: true, vertical: "top" }
    sheet.getCell(`D${r}`).alignment = { wrapText: true, vertical: "top" }
  }

  applyDataValidations(sheet, sorted)
}

interface SummaryRowSpec {
  category: string | null // null → 整體 (no category filter)
  source: string
}

const SUMMARY_ROWS: readonly SummaryRowSpec[] = [
  ...ALL_CATEGORIES.flatMap((cat) => ALL_SOURCES.map((src) => ({ category: cat, source: src }))),
  { category: null, source: "AGENT" },
  { category: null, source: "LLM" },
  { category: null, source: LIANG_ADAPTED },
]

const OVERALL_LABEL = "整體"

// eslint-disable-next-line no-magic-numbers -- fixed worksheet column widths (layout data)
const METRICS_COLUMN_WIDTHS = [30, 14, 10, 8, 8, 14, 22]

// 統計指標 sheet 只剩單一彙總表（類別×來源＋整體），由 buildSummarySection 依序寫入，
// 無跨段 row 依賴，故不需預先計算列範圍。
const SPACER_ROWS = 1

// ─────────────────────────────────────────────────────────────────────────────
// Section builders — each is self-contained and returns the next row index
// (including trailing spacer where appropriate). The orchestrator below never
// touches row math itself.
// ─────────────────────────────────────────────────────────────────────────────

const HEADER_FILL: Fill = {
  type: "pattern",
  pattern: "solid",
  fgColor: { argb: "FFEFEFEF" },
}

const writeSectionHeader = (sheet: WorksheetLike, row: number, text: string): void => {
  const cell = sheet.getCell(`A${row}`)
  cell.value = text
  cell.font = { bold: true, size: 12 }
  sheet.mergeCells(`A${row}:G${row}`)
}

const writeTableHeader = (sheet: WorksheetLike, row: number, headers: readonly string[]): void => {
  const headerRow = sheet.getRow(row)
  for (const [i, h] of headers.entries()) {
    headerRow.getCell(i + 1).value = h
  }
  headerRow.font = { bold: true }
  headerRow.alignment = { horizontal: "center" }
  headerRow.fill = HEADER_FILL
}

const SUMMARY_HEADERS = ["類別", "來源", "TP Count", "FP", "N/A", "格式轉換錯誤", "精確率"] as const

const buildSummarySection = (sheet: WorksheetLike, startRow: number): number => {
  let row = startRow
  writeSectionHeader(sheet, row++, "=== 本篇標註統計 ===")
  writeTableHeader(sheet, row++, SUMMARY_HEADERS)

  for (const spec of SUMMARY_ROWS) {
    const r = row
    const isOverall = spec.category === null
    sheet.getCell(`A${r}`).value = isOverall ? OVERALL_LABEL : spec.category!
    sheet.getCell(`B${r}`).value = spec.source

    const buildCriteria = (extra: readonly Criterion[]): readonly Criterion[] => {
      const base: Criterion[] = [{ col: COL.source, value: cellRef(`B${r}`) }]
      if (!isOverall) base.push({ col: COL.category, value: cellRef(`A${r}`) })
      return [...base, ...extra]
    }

    sheet.getCell(`C${r}`).value = {
      formula: countifs(buildCriteria([{ col: COL.annotation, value: lit("TP") }])),
    }
    sheet.getCell(`D${r}`).value = {
      formula: countifs(buildCriteria([{ col: COL.annotation, value: lit("FP") }])),
    }
    sheet.getCell(`E${r}`).value = {
      formula: countifs(buildCriteria([{ col: COL.annotation, value: lit("NA") }])),
    }
    // 格式轉換錯誤 only applies to AGENT (Sage) — LLM / LIANG-ADAPTED rows display "—".
    // B column on this row holds the source label, so we branch on it.
    const conversionFormula = countifs(
      buildCriteria([
        { col: COL.annotation, value: lit("FP") },
        { col: COL.conversionError, value: lit("v") },
      ])
    )
    sheet.getCell(`F${r}`).value = {
      formula: `IF(B${r}="AGENT",${conversionFormula},"${NOT_APPLICABLE}")`,
    }
    // 精確率 = TP/(TP+FP)，分組內合併計算；TP+FP=0 時回空白。供單篇快速檢核，
    // 非論文最終 Macro Precision，後者由彙整 script 另算。
    sheet.getCell(`G${r}`).value = {
      formula: `IFERROR(C${r}/(C${r}+D${r}),"")`,
    }
    sheet.getCell(`G${r}`).numFmt = "0.0000"

    if (isOverall) {
      sheet.getRow(r).font = { bold: true }
    }
    row++
  }
  return row + SPACER_ROWS
}

// ─────────────────────────────────────────────────────────────────────────────
// 統計指標 sheet：單一彙總表（類別×來源＋整體）供標註品質快速檢核。
// ─────────────────────────────────────────────────────────────────────────────
const buildMetricsSheet = (workbook: WorkbookLike): void => {
  const sheet = workbook.addWorksheet(METRICS_SHEET)
  sheet.columns = METRICS_COLUMN_WIDTHS.map((width) => ({ width }))

  buildSummarySection(sheet, 1)
}

export const generateXLSX = async (mistakes: ThesisMistake[]): Promise<Blob> => {
  const ExcelJS = await getExcelJS()
  const workbook = new ExcelJS.Workbook()
  workbook.creator = "SAGE"
  workbook.created = new Date()

  buildDataSheet(workbook, mistakes)
  buildMetricsSheet(workbook)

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

const MAX_FILENAME_LENGTH = 80

// Strip characters illegal in filenames (Windows + cross-platform), collapse
// whitespace, trim, and cap length so the download name stays sane.
const sanitizeFilename = (name: string): string =>
  name
    .replace(/[\\/:*?"<>|]/gu, "")
    .replace(/\s+/gu, " ")
    .trim()
    .slice(0, MAX_FILENAME_LENGTH)

export const exportToXLSX = async (
  mistakes: ThesisMistake[],
  thesisName?: string,
  // Toast texts are passed in by the calling component (module-level code
  // cannot call useTranslations); falls back to English when omitted.
  messages?: { exportSuccess: string; exportFailed: string }
): Promise<void> => {
  try {
    const blob = await generateXLSX(mistakes)
    const date = new Date().toISOString().split("T")[0]
    const base = thesisName != null && thesisName !== "" ? sanitizeFilename(thesisName) : ""
    const filename = `${base !== "" ? base : "thesis-analysis"}-${date}.xlsx`
    downloadBlob(blob, filename)
    toast.success(messages?.exportSuccess ?? "Excel report exported successfully")
  } catch (error) {
    console.error("[Export XLSX]", error)
    toast.error(messages?.exportFailed ?? "Failed to export Excel report")
  }
}
