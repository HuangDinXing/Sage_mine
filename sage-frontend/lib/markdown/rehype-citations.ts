/**
 * A tiny rehype plugin that turns pandoc-style citation markers into elements
 * the preview can render as interactive React components.
 *
 * It recognises `[@key]` and grouped `[@a; @b]` forms inside ordinary text and
 * replaces them with a `<cite data-cite-keys="a,b">` element, leaving code,
 * math and pre blocks untouched. Resolution against the thesis references (CSL
 * formatting, bibliography, etc.) happens in the React `cite` component — this
 * plugin only marks where the citations are, so the citation feature can grow
 * without touching the parser.
 */

export interface HastNode {
  type?: string
  tagName?: string
  value?: string
  properties?: Record<string, unknown>
  children?: HastNode[]
}

// Subtrees whose text must never be scanned for citation markers.
const SKIP_TAGS = new Set(["code", "pre", "script", "style"])

// One bracketed citation group, e.g. "[@smith2020]" or "[@a; -@b, p. 4]".
const CITATION_GROUP = /\[(-?@[^\]]+)\]/gu
// Individual keys within a group; matches the pandoc cite-key charset loosely.
const CITE_KEY = /-?@([\w:.#$%&+?<>~/-]+)/gu

// pandoc-crossref reference prefixes (sec:, fig:, tbl:, eq: …). These are
// cross-references to document elements, not bibliography citations, so the
// React layer renders them as anchor links instead of numbered references.
const CROSSREF_PREFIX = /^(?:sec|fig|tbl|tab|eq|lst|thm|def):/u

export const isCrossRefKey = (key: string): boolean => CROSSREF_PREFIX.test(key)

const shouldSkip = (node: HastNode): boolean => node.tagName != null && SKIP_TAGS.has(node.tagName)

const isKatex = (node: HastNode): boolean => {
  const cls = node.properties?.className
  return (
    Array.isArray(cls) && cls.some((name) => typeof name === "string" && name.includes("katex"))
  )
}

const extractKeys = (group: string): string[] => {
  const keys: string[] = []
  for (const match of group.matchAll(CITE_KEY)) {
    keys.push(match[1])
  }
  return keys
}

// Every cite key in document order (duplicates kept), used to assign
// appearance-order citation numbers in the React layer.
export const citeKeysInOrder = (text: string): string[] => {
  const keys: string[] = []
  for (const match of text.matchAll(CITATION_GROUP)) {
    keys.push(...extractKeys(match[1]))
  }
  return keys
}

// Split a text value into alternating plain-text and <cite> nodes.
const splitTextNode = (value: string): HastNode[] => {
  const out: HastNode[] = []
  let cursor = 0

  for (const match of value.matchAll(CITATION_GROUP)) {
    const start = match.index
    if (start > cursor) {
      out.push({ type: "text", value: value.slice(cursor, start) })
    }

    const keys = extractKeys(match[1])
    if (keys.length > 0) {
      out.push({
        type: "element",
        tagName: "cite",
        properties: { dataCiteKeys: keys.join(",") },
        children: [{ type: "text", value: match[0] }],
      })
    } else {
      out.push({ type: "text", value: match[0] })
    }

    cursor = start + match[0].length
  }

  if (cursor < value.length) {
    out.push({ type: "text", value: value.slice(cursor) })
  }

  return out
}

const transformChildren = (node: HastNode): void => {
  if (node.children == null || shouldSkip(node) || isKatex(node)) return

  const next: HastNode[] = []
  for (const child of node.children) {
    if (child.type === "text" && typeof child.value === "string" && child.value.includes("[@")) {
      next.push(...splitTextNode(child.value))
    } else {
      transformChildren(child)
      next.push(child)
    }
  }
  node.children = next
}

export const rehypeCitations = () => (tree: HastNode) => {
  transformChildren(tree)
}
