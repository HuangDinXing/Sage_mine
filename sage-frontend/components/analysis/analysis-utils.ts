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
  getCell(col: number): CellLike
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
  getCell(addr: string): CellLike
  getRow(n: number): RowLike
  mergeCells(range: string): void
  addRow(values: unknown[]): void
  dataValidations: { add(range: string, opts: DataValidationOptions): void }
}

type WorksheetOptions = {
  views?: Array<{ state: "frozen"; ySplit: number }>
}

type WorkbookLike = {
  creator: string
  created: Date
  addWorksheet(name: string, opts?: WorksheetOptions): WorksheetLike
  xlsx: { writeBuffer(): Promise<ArrayBuffer> }
}

type ExcelJSModule = {
  Workbook: new () => WorkbookLike
}

// Lazy-loaded singleton: avoids re-importing exceljs on every export call.
// `??=` (ES2021 logical-assignment) caches the in-flight Promise so concurrent
// exports share one network round-trip.
let excelJSPromise: Promise<ExcelJSModule> | null = null
const getExcelJS = (): Promise<ExcelJSModule> =>
  (excelJSPromise ??= import("exceljs").then(
    // exceljs is CJS; with esModuleInterop, `.default` is the namespace.
    // Fall back to the module itself when no default is present.
    m => (m as unknown as { default?: ExcelJSModule }).default ?? (m as unknown as ExcelJSModule)
  ))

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

export const calculateRuleTypeDistribution = (mistakes: ThesisMistake[]): ChartDataItem[] =>
  Object.entries(Object.groupBy(mistakes, m => m.rule_type)).map(([name, items]) => ({
    name,
    value: items?.length ?? 0,
  }))

// ─────────────────────────────────────────────────────────────────────────────
// XLSX export
//
// Output is a workbook with two sheets:
//   1. 標註資料  : one row per detected mistake, plus annotator columns
//                  (TP/FP/NA dropdown, 格式轉換錯誤 mark).
//   2. 統計指標  : pre-built per-paper summary tables. Counts use Excel
//                  COUNTIFS referencing the 標註資料 sheet, so values update
//                  automatically as the annotator fills in the dropdowns.
//
// Metric alignment (thesis outline §4.2.1, dual metric):
//   - TP Count : raw |W_correct| count, reported per system / per category.
//   - Macro Precision : within-rule micro pool then across-rule macro average.
//     Per-paper Macro = average of per-rule P_r within this paper. The final
//     paper-level Macro Precision (pooled TP/FP across N papers per rule, then
//     macro across rules) is computed by a separate aggregation script that
//     reads the 標註資料 sheet — NOT by this workbook.
//   - 格式轉換錯誤 mark : retained for §5.3 construct-validity discussion and
//     §4.7 qualitative attribution; no longer drives any automatic metric.
//
// Category mapping is taken from thesis/標註.md §七.
// ─────────────────────────────────────────────────────────────────────────────

const SOURCE_LABEL: Record<string, string> = {
  agent: "AGENT",
  pure_llm: "LLM",
  liang_adapted_baseline: "LIANG-ADAPTED",
}

const CATEGORY_LABELS = {
  one: "類別一：格式與排版",
  two: "類別二：內容結構與完整性",
  three: "類別三：論述邏輯與連貫性",
  four: "類別四：圖文說明與解釋",
  unknown: "未分類",
} as const

const RULE_TO_CATEGORY = {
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
} as const satisfies Record<string, string>

// Literal-union of all 35 rule names; useful for compile-time typo detection
// when consumers wire up rule-specific behavior.
export type RuleName = keyof typeof RULE_TO_CATEGORY

// Backend may emit rule_type strings outside the 35-rule list (legacy rules,
// experimental rules); accept any string but fall back to "未分類".
const getCategory = (ruleType: string): string =>
  (RULE_TO_CATEGORY as Record<string, string>)[ruleType] ?? CATEGORY_LABELS.unknown

// All 35 rules in canonical order — matches thesis/8-appendix/rules.md exactly
// (insertion order of RULE_TO_CATEGORY mirrors the rules.md table).
const ALL_RULES = Object.keys(RULE_TO_CATEGORY) as RuleName[]

// Index lookups for stable sorting of detected mistakes in Sheet 1. Anchored
// to rules.md so reviewers always see the same rule sequence regardless of
// the backend's emission order.
const RULE_ORDER_INDEX: Record<string, number> = Object.fromEntries(
  ALL_RULES.map((name, i) => [name, i]),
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

const COL = Object.fromEntries(
  DATA_COLUMNS.map((c, i) => [c.key, String.fromCharCode(65 + i)])
) as Record<DataColumnKey, string>

const DATA_HEADERS = DATA_COLUMNS.map(c => c.header)
const DATA_COLUMN_WIDTHS = DATA_COLUMNS.map(c => c.width)

// Sheet 2 (統計指標) Section 3 column schema. Section 2's AVERAGEIFS formula
// uses these constants — keep semantics aligned with the ruleHeaders array
// in buildMetricsSheet.
const RULE_COL = {
  name: "A",
  category: "B",
  source: "C",
  tp: "D",
  fp: "E",
  na: "F",
  conversionError: "G",
  pr: "H",
} as const

const ALL_CATEGORIES = [
  CATEGORY_LABELS.one,
  CATEGORY_LABELS.two,
  CATEGORY_LABELS.three,
  CATEGORY_LABELS.four,
] as const

const ALL_SOURCES = ["AGENT", "LLM", "LIANG-ADAPTED"] as const

const SOURCE_ORDER_INDEX: Record<string, number> = Object.fromEntries(
  ALL_SOURCES.map((s, i) => [s, i]),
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

const toSourceLabel = (rawSource: string): string =>
  SOURCE_LABEL[rawSource] ?? rawSource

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
const cellRef = (ref: string): CriterionValue => ({ kind: "cell", ref })

type Criterion = { readonly col: string; readonly value: CriterionValue }

const countifs = (criteria: readonly Criterion[]): string => {
  const parts = criteria.map(({ col, value }) => {
    const v = value.kind === "literal" ? `"${value.value}"` : value.ref
    return `${ref(col)},${v}`
  })
  return `COUNTIFS(${parts.join(",")})`
}

// ─── Workbook builder ────────────────────────────────────────────────────────

interface CoverageStats {
  sageTotal: number
  llmTotal: number
  liangAdaptedBaselineTotal: number
  sageRules: number
  llmRules: number
  liangAdaptedBaselineRules: number
}

const computeCoverage = (mistakes: ThesisMistake[]): CoverageStats => {
  const sage = mistakes.filter(m => m.source === "agent")
  const llm = mistakes.filter(m => m.source === "pure_llm")
  const liangAdaptedBaseline = mistakes.filter(m => m.source === "liang_adapted_baseline")
  return {
    sageTotal: sage.length,
    llmTotal: llm.length,
    liangAdaptedBaselineTotal: liangAdaptedBaseline.length,
    sageRules: new Set(sage.map(m => m.rule_type)).size,
    llmRules: new Set(llm.map(m => m.rule_type)).size,
    liangAdaptedBaselineRules: new Set(liangAdaptedBaseline.map(m => m.rule_type)).size,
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

  if (sorted.length > 0) {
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
            error: "LLM / Liang-adapted Baseline 皆走 PDF multimodal 介面，不經 PDF→Markdown 轉換，故格式轉換錯誤標記不適用（詳 outline §4.1.3 / §5.3）。",
          }
    }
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
  { category: null, source: "LIANG-ADAPTED" },
]

const OVERALL_LABEL = "整體"

const METRICS_COLUMN_WIDTHS = [30, 14, 10, 8, 8, 14, 22, 14]

// ─────────────────────────────────────────────────────────────────────────────
// Metrics sheet layout — single source of truth for row math.
//
// Section 2's Macro Precision formula references Section 3's per-rule P_r
// values, so Section 3's data-row range must be known before Section 2 is
// built. Hoisting the math to module level avoids stateful "where am I?"
// bookkeeping during sub-builder coordination.
//
//   Section 1 (coverage)         : rows 1 to COVERAGE_ROWS                (= 6)
//   spacer                       : 1 row
//   Section 2 (dual metric)      : SECTION_HEADER + TABLE_HEADER + 10     (= 12)
//   spacer                       : 1 row
//   Section 3 (rule breakdown)   : SECTION_HEADER + TABLE_HEADER + 70     (data: rows 23-92)
//   spacer                       : 1 row
//   Section 4 (formula notes)    : SECTION_HEADER + N notes
// ─────────────────────────────────────────────────────────────────────────────
const SECTION_HEADER_ROWS = 1
const TABLE_HEADER_ROWS = 1
const SPACER_ROWS = 1
const COVERAGE_ROWS = SECTION_HEADER_ROWS + 8 // 8 static stats (3 sources × counts + 2 coverage ratios)

const RULE_BREAKDOWN_DATA_START_ROW =
  COVERAGE_ROWS +
  SPACER_ROWS +
  SECTION_HEADER_ROWS +
  TABLE_HEADER_ROWS +
  SUMMARY_ROWS.length +
  SPACER_ROWS +
  SECTION_HEADER_ROWS +
  TABLE_HEADER_ROWS +
  1
const RULE_BREAKDOWN_DATA_END_ROW =
  RULE_BREAKDOWN_DATA_START_ROW + ALL_RULES.length * ALL_SOURCES.length - 1

// Helper for Section 2 AVERAGEIFS formulas: produces a range over Section 3.
// Pass RULE_COL.pr / RULE_COL.category / RULE_COL.source to stay self-
// documenting; raw letters would silently mis-target if Section 3 columns
// are ever reordered.
const ruleRange = (col: string): string =>
  `${col}${RULE_BREAKDOWN_DATA_START_ROW}:${col}${RULE_BREAKDOWN_DATA_END_ROW}`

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
  sheet.mergeCells(`A${row}:H${row}`)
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

const buildCoverageSection = (
  sheet: WorksheetLike,
  coverage: CoverageStats,
  startRow: number
): number => {
  let row = startRow
  writeSectionHeader(sheet, row++, "=== 規則觸發覆蓋率（系統匯出當下統計，不隨標註變動） ===")
  const staticRows: Array<[string, string | number]> = [
    ["SAGE 觸發唯一規則數 |R_SAGE|", coverage.sageRules],
    ["Naive LLM 觸發唯一規則數 |R_Naive|", coverage.llmRules],
    ["Liang-adapted Baseline 觸發唯一規則數 |R_Liang|", coverage.liangAdaptedBaselineRules],
    [
      "Rule Coverage (|R_Naive| / |R_SAGE|)",
      coverage.sageRules > 0 ? Number((coverage.llmRules / coverage.sageRules).toFixed(4)) : "N/A",
    ],
    [
      "Rule Coverage (|R_Liang| / |R_SAGE|)",
      coverage.sageRules > 0 ? Number((coverage.liangAdaptedBaselineRules / coverage.sageRules).toFixed(4)) : "N/A",
    ],
    ["SAGE 總項目數", coverage.sageTotal],
    ["Naive LLM 總項目數", coverage.llmTotal],
    ["Liang-adapted Baseline 總項目數", coverage.liangAdaptedBaselineTotal],
  ]
  for (const [label, value] of staticRows) {
    sheet.getCell(`A${row}`).value = label
    sheet.getCell(`B${row}`).value = value
    row++
  }
  return row + SPACER_ROWS
}

const DUAL_METRIC_HEADERS = [
  "類別",
  "來源",
  "TP Count",
  "FP",
  "N/A",
  "格式轉換錯誤",
  "本篇 Macro Precision",
  "不適用比例",
] as const

const buildDualMetricSection = (sheet: WorksheetLike, startRow: number): number => {
  let row = startRow
  writeSectionHeader(sheet, row++, "=== 本篇雙指標（單篇自查；跨篇 Macro 由彙整 script 計算） ===")
  writeTableHeader(sheet, row++, DUAL_METRIC_HEADERS)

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
      ]),
    )
    sheet.getCell(`F${r}`).value = {
      formula: `IF(B${r}="AGENT",${conversionFormula},"${NOT_APPLICABLE}")`,
    }
    // 本篇 Macro Precision = AVG of per-rule P_r values (from Section 3),
    // filtered by source (always) and category (when not overall).
    // P_r cells return "" when TP+FP=0, which AVERAGEIFS skips automatically.
    const macroArgs = isOverall
      ? `${ruleRange(RULE_COL.pr)},${ruleRange(RULE_COL.source)},B${r}`
      : `${ruleRange(RULE_COL.pr)},${ruleRange(RULE_COL.category)},A${r},${ruleRange(RULE_COL.source)},B${r}`
    sheet.getCell(`G${r}`).value = {
      formula: `IFERROR(AVERAGEIFS(${macroArgs}),"")`,
    }
    sheet.getCell(`G${r}`).numFmt = "0.0000"
    sheet.getCell(`H${r}`).value = {
      formula: `IFERROR(E${r}/(C${r}+D${r}+E${r}),"")`,
    }
    sheet.getCell(`H${r}`).numFmt = "0.0000"

    if (isOverall) {
      sheet.getRow(r).font = { bold: true }
    }
    row++
  }
  return row + SPACER_ROWS
}

const RULE_BREAKDOWN_HEADERS = [
  "規則名稱",
  "類別",
  "來源",
  "TP",
  "FP",
  "N/A",
  "格式轉換錯誤",
  "本篇 P_r",
] as const

const buildRuleBreakdownSection = (sheet: WorksheetLike, startRow: number): number => {
  let row = startRow
  writeSectionHeader(
    sheet,
    row++,
    "=== 本篇規則明細（35 條規則 × 2 來源；驅動 Section 2 Macro） ==="
  )
  writeTableHeader(sheet, row++, RULE_BREAKDOWN_HEADERS)

  for (const ruleName of ALL_RULES) {
    for (const src of ALL_SOURCES) {
      const r = row
      sheet.getCell(`${RULE_COL.name}${r}`).value = ruleName
      sheet.getCell(`${RULE_COL.category}${r}`).value = getCategory(ruleName)
      sheet.getCell(`${RULE_COL.source}${r}`).value = src

      const buildRuleCriteria = (extra: readonly Criterion[]): readonly Criterion[] => [
        { col: COL.ruleType, value: cellRef(`${RULE_COL.name}${r}`) },
        { col: COL.source, value: cellRef(`${RULE_COL.source}${r}`) },
        ...extra,
      ]

      sheet.getCell(`${RULE_COL.tp}${r}`).value = {
        formula: countifs(buildRuleCriteria([{ col: COL.annotation, value: lit("TP") }])),
      }
      sheet.getCell(`${RULE_COL.fp}${r}`).value = {
        formula: countifs(buildRuleCriteria([{ col: COL.annotation, value: lit("FP") }])),
      }
      sheet.getCell(`${RULE_COL.na}${r}`).value = {
        formula: countifs(buildRuleCriteria([{ col: COL.annotation, value: lit("NA") }])),
      }
      // 格式轉換錯誤 only applies to AGENT — LLM / LIANG-ADAPTED rows display "—".
      // C column (RULE_COL.source) on this row holds the source label.
      const conversionFormula = countifs(
        buildRuleCriteria([
          { col: COL.annotation, value: lit("FP") },
          { col: COL.conversionError, value: lit("v") },
        ]),
      )
      sheet.getCell(`${RULE_COL.conversionError}${r}`).value = {
        formula: `IF(${RULE_COL.source}${r}="AGENT",${conversionFormula},"${NOT_APPLICABLE}")`,
      }
      const prCell = sheet.getCell(`${RULE_COL.pr}${r}`)
      prCell.value = {
        formula: `IFERROR(${RULE_COL.tp}${r}/(${RULE_COL.tp}${r}+${RULE_COL.fp}${r}),"")`,
      }
      prCell.numFmt = "0.0000"
      row++
    }
  }
  return row + SPACER_ROWS
}

const FORMULA_NOTES: readonly string[] = [
  "本工作簿輸出為「單篇」結果。論文最終雙指標（跨 N 篇）由獨立彙整 script 讀取『標註資料』表計算，不取自本表。",
  "指標 A：TP Count = 該分組 TP 個數；單篇直接看 C 欄、跨篇加總由 script 處理。",
  "指標 B（單篇）：規則明細之『本篇 P_r』= TP/(TP+FP)（規則內單篇只有一筆，micro pool 退化為此式）。",
  "指標 B（單篇 Macro）：類別概覽之『本篇 Macro Precision』= AVERAGEIFS 對應分組的 P_r 等權平均；未觸發規則（P_r 為空）自動排除。",
  "指標 B（跨篇 Macro，論文最終值）：先對每條規則跨 N 篇加總 TP/FP 得規則層 P_r，再對所有檢出規則取算術平均；由 script 計算、不在本表呈現。",
  "不適用比例 = N/A / (TP+FP+N/A)；輔助標註者觀察規則適用性，非主指標。",
  "格式轉換錯誤標記：僅 AGENT 列可標。請在標為 FP 的 AGENT 列上於 H 欄填 v（FP 起因於 PDF→Markdown 跑版時）；本標記僅供 §5.3 構念效度與 §4.7 歸因分析使用，不驅動本表任何自動公式。",
  "格式轉換錯誤對 LLM / Liang-adapted Baseline 皆不適用：兩者皆走 PDF multimodal 介面、不經 PDF→Markdown 轉換（詳 outline §4.1.3 / §5.3），故 LLM / LIANG-ADAPTED 列 H 欄預填「—」並鎖定；類別概覽 / 規則明細之格式轉換錯誤統計欄對該兩列亦顯示「—」。",
  "Sheet 1 排序：規則依 thesis/8-appendix/rules.md 順序排列（類別一 11 條 → 二 10 條 → 三 9 條 → 四 5 條），同規則內依 AGENT → LLM → LIANG-ADAPTED 順序排列；穩定排序保留後端原始相對順序。",
  "規則子集分析（實驗四 §4.6）：由 script 在跨篇彙整時剔除 10 條格式類規則重算雙指標，不在本表計算。",
  "未分類規則（不在 35 條規則清單內）不會出現在『規則明細』，但仍計入『類別概覽』之『整體』列 TP/FP/NA 計數。",
]

const buildFormulaNotesSection = (sheet: WorksheetLike, startRow: number): number => {
  let row = startRow
  writeSectionHeader(sheet, row++, "=== 指標計算公式說明（對齊 outline §4.2.1 雙指標設計） ===")
  for (const text of FORMULA_NOTES) {
    sheet.getCell(`A${row}`).value = text
    sheet.mergeCells(`A${row}:H${row}`)
    row++
  }
  return row
}

// ─────────────────────────────────────────────────────────────────────────────
// Orchestrator: sequences the four section builders. Each builder returns the
// next available row (including trailing spacer where appropriate), so the
// orchestrator never touches row math itself.
// ─────────────────────────────────────────────────────────────────────────────
const buildMetricsSheet = (workbook: WorkbookLike, mistakes: ThesisMistake[]): void => {
  const sheet = workbook.addWorksheet(METRICS_SHEET)
  sheet.columns = METRICS_COLUMN_WIDTHS.map(width => ({ width }))

  const coverage = computeCoverage(mistakes)

  let row = 1
  row = buildCoverageSection(sheet, coverage, row)
  row = buildDualMetricSection(sheet, row)
  row = buildRuleBreakdownSection(sheet, row)
  buildFormulaNotesSection(sheet, row)
}

export const generateXLSX = async (mistakes: ThesisMistake[]): Promise<Blob> => {
  const ExcelJS = await getExcelJS()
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
