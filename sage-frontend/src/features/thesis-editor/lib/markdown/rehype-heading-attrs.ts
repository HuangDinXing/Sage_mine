/**
 * Applies pandoc-style header attributes to headings: a trailing `{#sec:1}`
 * (optionally with classes/attributes) sets the heading's `id` and is removed
 * from the rendered text, so headings become anchor targets that
 * pandoc-crossref references like `[@sec:1]` can link to.
 */

import type { HastNode } from "@/features/thesis-editor/lib/markdown/rehype-citations"

const HEADINGS = new Set(["h1", "h2", "h3", "h4", "h5", "h6"])

// Trailing `{#id ...}` at the end of the heading text.
const HEADING_ATTR = /\s*\{#([^\s}]+)[^}]*\}\s*$/u

const applyHeadingId = (heading: HastNode): void => {
  if (heading.children == null) return

  let lastText: HastNode | undefined
  for (const child of heading.children) {
    if (child.type === "text" && typeof child.value === "string") lastText = child
  }
  if (lastText?.value == null) return

  const match = HEADING_ATTR.exec(lastText.value)
  if (match == null) return

  lastText.value = lastText.value.slice(0, match.index).replace(/\s+$/u, "")
  heading.properties = { ...(heading.properties ?? {}), id: match[1] }
}

const visit = (node: HastNode): void => {
  if (node.children == null) return
  for (const child of node.children) {
    if (child.tagName != null && HEADINGS.has(child.tagName)) applyHeadingId(child)
    visit(child)
  }
}

export const rehypeHeadingAttrs = () => (tree: HastNode) => {
  visit(tree)
}
