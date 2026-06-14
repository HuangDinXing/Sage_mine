export type Alignment = "left" | "center" | "right"

export interface TableData {
  headers: string[]
  rows: string[][]
  alignments: Alignment[]
}

const separatorFor = (align: Alignment): string => {
  if (align === "center") return ":---:"
  if (align === "right") return "---:"
  return ":---"
}

const toRow = (cells: string[]): string => `| ${cells.join(" | ")} |`

export const generateTableMarkdown = (data: TableData): string => {
  const separators = data.alignments.map(separatorFor)
  const lines = [toRow(data.headers), toRow(separators), ...data.rows.map(toRow)]
  return `${lines.join("\n")}\n`
}

export const buildTableSnippet = (data: TableData, caption: string, label: string): string => {
  const markdown = generateTableMarkdown(data)
  const trimmedCaption = caption.trim()
  if (trimmedCaption === "") return markdown
  const fragment = label.trim() !== "" ? label.trim() : "table"
  return `${markdown}\n: ${trimmedCaption} {#tbl:${fragment}}\n`
}
