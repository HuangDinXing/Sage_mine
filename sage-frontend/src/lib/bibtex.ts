import type { ReferenceCreate } from "@/types/models"

import type { FieldValue, Name } from "@retorquere/bibtex-parser"

// Entry types the references editor knows how to render; anything else maps to
// "misc" so the type Select always has a matching option. Keep in sync with
// ENTRY_TYPES in references-pane.tsx.
const ENTRY_TYPE_MAP: Record<string, ReferenceCreate["entry_type"]> = {
  article: "article",
  book: "book",
  booklet: "book",
  inbook: "incollection",
  incollection: "incollection",
  inproceedings: "inproceedings",
  conference: "inproceedings",
  proceedings: "inproceedings",
  phdthesis: "thesis",
  mastersthesis: "thesis",
  thesis: "thesis",
  techreport: "techreport",
}

const mapEntryType = (bibType: string): string => ENTRY_TYPE_MAP[bibType.toLowerCase()] ?? "misc"

const blankToUndefined = (value: string): string | undefined => {
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : undefined
}

const isString = (value: string | Name): value is string => typeof value === "string"

const formatCreators = (names: Name[]): string | undefined => {
  const parts = names
    .map((name) => {
      if (name.name != null && name.name.length > 0) return name.name
      const last = [name.prefix, name.lastName].filter(Boolean).join(" ")
      const lastFirst = [last, name.firstName].filter(Boolean).join(", ")
      return [lastFirst, name.suffix].filter(Boolean).join(", ")
    })
    .filter((part) => part.length > 0)
  return parts.length > 0 ? parts.join(" and ") : undefined
}

// Flatten a parsed field into the single trimmed string our model stores.
const asText = (value: FieldValue | undefined): string | undefined => {
  if (value == null) return undefined
  if (typeof value === "string") return blankToUndefined(value)
  if (value.length === 0) return undefined
  if (value.every(isString)) return blankToUndefined(value.join(", "))
  return formatCreators(value.filter((item): item is Name => !isString(item)))
}

const asYear = (value: FieldValue | undefined): number | undefined => {
  const text = asText(value)
  if (text == null) return undefined
  const match = /\d{4}/u.exec(text)
  return match != null ? parseInt(match[0], 10) : undefined
}

export interface ParsedBibtex {
  /** Entries ready to become references (no id/thesis_id yet). */
  references: ReferenceCreate[]
  /** Number of entries the parser could not read. */
  errorCount: number
}

// Parse raw BibTeX text into reference drafts. The parser is loaded lazily so
// its (sizeable) LaTeX machinery only ships when the user actually imports.
export async function parseBibtex(input: string): Promise<ParsedBibtex> {
  const { parse } = await import("@retorquere/bibtex-parser")
  // sentenceCase: false keeps the original title casing; braces and LaTeX
  // commands are still resolved to plain unicode.
  const bib = parse(input, { sentenceCase: false })

  const references = bib.entries.map<ReferenceCreate>((entry) => {
    const { fields } = entry
    return {
      entry_type: mapEntryType(entry.type),
      cite_key: entry.key,
      title: asText(fields.title),
      author: asText(fields.author) ?? asText(fields.editor),
      year: asYear(fields.year ?? fields.date),
      journal: asText(fields.journal ?? fields.journaltitle),
      volume: asText(fields.volume),
      number: asText(fields.number ?? fields.issue),
      pages: asText(fields.pages),
      publisher: asText(fields.publisher),
      booktitle: asText(fields.booktitle),
      url: asText(fields.url),
      note: asText(fields.note),
    }
  })

  return { references, errorCount: bib.errors.length }
}
