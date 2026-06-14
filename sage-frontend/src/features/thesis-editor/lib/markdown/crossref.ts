/**
 * pandoc-crossref numbering and labels for the preview.
 *
 * The backend runs the `pandoc-crossref` filter with default settings, so this
 * mirrors its behaviour closely enough for the live preview:
 *   - sections (`{#sec:…}`) are numbered hierarchically from the heading tree
 *     (`top-level-division: chapter` → h1 is a chapter, h2 is `1.1`, …)
 *   - figures / tables / equations / listings are numbered sequentially per kind
 *     in document order (default crossref numbering, no per-chapter reset)
 *
 * Label text follows the thesis output language: English (pandoc-crossref
 * defaults, "fig. 1" / "Table 1") for `language === "en"`, Chinese otherwise.
 */

export type CrossRefKind = "sec" | "fig" | "tbl" | "eq" | "lst"

export interface CrossRefTarget {
  kind: CrossRefKind
  /** Display number, e.g. "4.6" for sections or "3" for figures. */
  number: string
}

export type CrossRefMap = Map<string, CrossRefTarget>

type RefLabel = (value: string) => string

export interface CrossRefLabels {
  /** Inline reference text, e.g. `[@fig:1]` → "fig. 1" / "圖 1". */
  ref: Record<CrossRefKind, RefLabel>
  /** Caption title prefix for captioned elements (figures, tables, listings). */
  captionTitle: Map<CrossRefKind, string>
  /** Separator between the caption number and the caption text. */
  captionDelim: string
}

const EN_LABELS: CrossRefLabels = {
  ref: {
    sec: (value) => `sec. ${value}`,
    fig: (value) => `fig. ${value}`,
    tbl: (value) => `tbl. ${value}`,
    eq: (value) => `eq. ${value}`,
    lst: (value) => `lst. ${value}`,
  },
  captionTitle: new Map<CrossRefKind, string>([
    ["fig", "Figure"],
    ["tbl", "Table"],
    ["lst", "Listing"],
  ]),
  captionDelim: ": ",
}

const ZH_LABELS: CrossRefLabels = {
  ref: {
    sec: (value) => value,
    fig: (value) => `圖 ${value}`,
    tbl: (value) => `表 ${value}`,
    eq: (value) => value,
    lst: (value) => `程式 ${value}`,
  },
  captionTitle: new Map<CrossRefKind, string>([
    ["fig", "圖"],
    ["tbl", "表"],
    ["lst", "程式"],
  ]),
  captionDelim: "：",
}

export const crossRefLabels = (language: string | undefined): CrossRefLabels =>
  language === "en" ? EN_LABELS : ZH_LABELS

// Strip code so labels inside code samples are never numbered.
const FENCED_CODE = /```[\s\S]*?```/gu
const INLINE_CODE = /`[^`]*`/gu

// ATX heading: capturing the hashes (level) and the trailing text.
const HEADING_LINE = /^(#{1,6})\s+(.*?)\s*$/u
// Trailing pandoc attribute block on a heading, e.g. "{#sec:1 .unnumbered}".
const HEADING_LABEL = /\{#([^\s}]+)([^}]*)\}\s*$/u
// Unnumbered marker inside a heading attribute block (`{-}` or `.unnumbered`).
const UNNUMBERED = /(?:^|\s)(?:-|\.unnumbered)(?=\s|$)/u

// fig/tbl/eq/lst labels anywhere in prose, scanned in document order per kind.
const ELEMENT_LABEL = /\{#((fig|tbl|eq|lst):[^\s}]+)\}/gu

const ELEMENT_KINDS = ["fig", "tbl", "eq", "lst"] as const
const toElementKind = (value: string): CrossRefKind | undefined =>
  ELEMENT_KINDS.find((kind) => kind === value)

const numberSections = (prose: string, map: CrossRefMap): void => {
  const counters: number[] = []

  for (const line of prose.split("\n")) {
    const heading = HEADING_LINE.exec(line)
    if (heading == null) continue

    const level = heading[1].length
    const label = HEADING_LABEL.exec(heading[2])
    if (label != null && UNNUMBERED.test(label[2])) continue

    // Initialise any skipped ancestor levels so the number never has gaps.
    while (counters.length < level - 1) {
      counters.push(1)
    }
    counters[level - 1] = (counters[level - 1] ?? 0) + 1
    counters.length = level

    if (label?.[1].startsWith("sec:") === true) {
      map.set(label[1], { kind: "sec", number: counters.join(".") })
    }
  }
}

const numberElements = (prose: string, map: CrossRefMap): void => {
  const counts = new Map<CrossRefKind, number>()

  for (const match of prose.matchAll(ELEMENT_LABEL)) {
    const kind = toElementKind(match[2])
    if (kind == null || map.has(match[1])) continue

    const next = (counts.get(kind) ?? 0) + 1
    counts.set(kind, next)
    map.set(match[1], { kind, number: String(next) })
  }
}

/** Scan the markdown source once and assign a number to every crossref label. */
export const buildCrossRefMap = (markdown: string): CrossRefMap => {
  const map: CrossRefMap = new Map()
  const prose = markdown.replace(FENCED_CODE, "").replace(INLINE_CODE, "")

  numberSections(prose, map)
  numberElements(prose, map)

  return map
}
