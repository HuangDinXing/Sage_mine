/**
 * Renders pandoc-crossref captioned elements in the preview.
 *
 * pandoc's caption syntax is not standard markdown, so by the time the source
 * reaches hast a table caption is just a paragraph of literal text
 * (": caption {#tbl:x}") and an implicit figure is a paragraph holding an image
 * plus the trailing "{#fig:x}" marker. This plugin turns those into a numbered,
 * anchorable caption/figure using the numbers computed in `buildCrossRefMap`:
 *
 *   - ": text {#tbl:label}"          → <div id="tbl:label">**Table N:** text</div>
 *   - "![alt](src){#fig:label}"      → <figure id="fig:label"><img/><figcaption>…</figcaption></figure>
 *
 * It also strips leftover "{#eq:…}" markers, which have no anchor of their own
 * (display math is consumed by rehype-katex), so they don't show as raw text.
 */

import type {
  CrossRefKind,
  CrossRefLabels,
  CrossRefMap,
} from "@/features/thesis-editor/lib/markdown/crossref"
import type { HastNode } from "@/features/thesis-editor/lib/markdown/rehype-citations"

interface CrossRefOptions {
  map: CrossRefMap
  labels: CrossRefLabels
}

// Subtrees whose text must never be rewritten.
const SKIP_TAGS = new Set(["code", "pre", "script", "style"])

// A table/listing caption paragraph: ": caption text {#tbl:label}".
const TABLE_CAPTION = /^:[ \t]+([\s\S]*?)[ \t]*\{#((?:tbl|lst):[^\s}]+)\}[ \t]*$/u
// Trailing figure marker on an implicit-figure paragraph.
const FIGURE_LABEL = /\{#(fig:[^\s}]+)\}[ \t]*$/u
// Equation markers, which we only strip (no anchor target exists).
const EQ_LABEL = /\{#eq:[^\s}]+\}/gu

const textOf = (node: HastNode): string => {
  if (typeof node.value === "string") return node.value
  if (node.children == null) return ""
  return node.children.map(textOf).join("")
}

const captionPrefix = (labels: CrossRefLabels, kind: CrossRefKind, number: string): string =>
  `${labels.captionTitle.get(kind) ?? ""} ${number}${labels.captionDelim}`

const captionChildren = (prefix: string, text: string): HastNode[] => [
  {
    type: "element",
    tagName: "strong",
    properties: {},
    children: [{ type: "text", value: prefix }],
  },
  { type: "text", value: text },
]

const tableCaption = (paragraph: HastNode, options: CrossRefOptions): HastNode | undefined => {
  const match = TABLE_CAPTION.exec(textOf(paragraph))
  if (match == null) return undefined

  const target = options.map.get(match[2])
  if (target == null) return undefined

  return {
    type: "element",
    tagName: "div",
    properties: {
      id: match[2],
      className: ["crossref-caption", "my-2", "text-center", "text-sm", "text-muted-foreground"],
    },
    children: captionChildren(captionPrefix(options.labels, target.kind, target.number), match[1]),
  }
}

const figure = (paragraph: HastNode, options: CrossRefOptions): HastNode | undefined => {
  const children = paragraph.children ?? []
  const elements = children.filter((child) => child.type === "element")
  const image = elements[0]
  if (elements.length !== 1 || image.tagName !== "img") return undefined

  const text = children.map((child) => (child.type === "text" ? (child.value ?? "") : "")).join("")
  const match = FIGURE_LABEL.exec(text.trimEnd())
  // Only an image and its marker — anything else means it isn't an implicit figure.
  if (match == null || text.replace(FIGURE_LABEL, "").trim() !== "") return undefined

  const target = options.map.get(match[1])
  if (target == null) return undefined

  const alt = typeof image.properties?.alt === "string" ? image.properties.alt : ""

  return {
    type: "element",
    tagName: "figure",
    properties: {
      id: match[1],
      className: ["crossref-figure", "my-4", "flex", "flex-col", "items-center"],
    },
    children: [
      image,
      {
        type: "element",
        tagName: "figcaption",
        properties: {
          className: [
            "crossref-caption",
            "mt-2",
            "text-center",
            "text-sm",
            "text-muted-foreground",
          ],
        },
        children: captionChildren(captionPrefix(options.labels, target.kind, target.number), alt),
      },
    ],
  }
}

const visit = (node: HastNode, options: CrossRefOptions): void => {
  if (node.children == null || (node.tagName != null && SKIP_TAGS.has(node.tagName))) return

  const next: HastNode[] = []
  for (const child of node.children) {
    if (child.type === "text" && typeof child.value === "string") {
      child.value = child.value.replace(EQ_LABEL, "")
      next.push(child)
      continue
    }
    if (child.tagName === "p") {
      const replacement = tableCaption(child, options) ?? figure(child, options)
      if (replacement != null) {
        next.push(replacement)
        continue
      }
    }
    visit(child, options)
    next.push(child)
  }
  node.children = next
}

export const rehypeCrossRef = (options: CrossRefOptions) => (tree: HastNode) => {
  if (options.map.size === 0) return
  visit(tree, options)
}
