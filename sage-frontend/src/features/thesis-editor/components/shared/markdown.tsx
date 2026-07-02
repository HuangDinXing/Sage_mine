"use client"

import type { ComponentPropsWithoutRef } from "react"
import { createContext, memo, useContext, useId, useMemo } from "react"

import ReactMarkdown from "react-markdown"
import rehypeHighlight from "rehype-highlight"
import rehypeKatex from "rehype-katex"
import remarkGfm from "remark-gfm"
import remarkMath from "remark-math"

import { Citation } from "@/features/thesis-editor/components/shared/citation"
import type { CitationStyle } from "@/features/thesis-editor/components/shared/citation"
import { MermaidDiagram } from "@/features/thesis-editor/components/shared/mermaid-diagram"
import type { CrossRefLabels, CrossRefMap } from "@/features/thesis-editor/lib/markdown/crossref"
import { buildCrossRefMap, crossRefLabels } from "@/features/thesis-editor/lib/markdown/crossref"
import { normalizeMath } from "@/features/thesis-editor/lib/markdown/normalize-math"
import type { HastNode } from "@/features/thesis-editor/lib/markdown/rehype-citations"
import {
  citeKeysInOrder,
  isCrossRefKey,
  rehypeCitations,
} from "@/features/thesis-editor/lib/markdown/rehype-citations"
import { rehypeCrossRef } from "@/features/thesis-editor/lib/markdown/rehype-crossref"
import { rehypeHeadingAttrs } from "@/features/thesis-editor/lib/markdown/rehype-heading-attrs"
import { remarkBr } from "@/features/thesis-editor/lib/markdown/remark-br"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import { createApiEndpoint } from "@/lib/api/core"
import { cn } from "@/lib/utils"
import type { Reference } from "@/types"

import type { Components, Options } from "react-markdown"

// How long to wait after the last edit before re-parsing. Consumers that stream
// (chat) pass 0 to render every chunk immediately.
const DEFAULT_DEBOUNCE = 300

// Stable plugin lists — order matters: math/highlight transform their blocks
// first, then citations split the remaining prose text.
const CITATION_STYLES = ["ieee", "nature", "apa-numeric"] as const
const toCitationStyle = (value: string | undefined): CitationStyle =>
  CITATION_STYLES.find((style) => style === value) ?? "ieee"

const REMARK_PLUGINS = [remarkGfm, remarkMath, remarkBr] satisfies Options["remarkPlugins"]

// Concatenate the text of a hast subtree — recovers the raw source of a code
// fence even after rehype-highlight has wrapped tokens in spans.
const nodeText = (node: HastNode | undefined): string => {
  if (node == null) return ""
  if (typeof node.value === "string") return node.value
  if (node.children == null) return ""
  return node.children.map(nodeText).join("")
}

type ImgProps = ComponentPropsWithoutRef<"img"> & { node?: HastNode }

const MarkdownImage = ({ src, alt, title }: ImgProps) => {
  if (typeof src !== "string" || src === "") return null
  const isAbsolute = /^https?:\/\//u.test(src) || src.startsWith("//")
  const finalUrl = isAbsolute ? src : createApiEndpoint(src)
  return (
    // eslint-disable-next-line @next/next/no-img-element -- preview renders API/user images of unknown size; next/image needs static dimensions
    <img
      alt={alt ?? ""}
      loading="lazy"
      src={finalUrl}
      style={{ maxWidth: "100%", height: "auto" }}
      title={title}
    />
  )
}

const MermaidBlock = ({ source }: { source: string }) => {
  const id = useId().replace(/[^a-z0-9-]/giu, "")
  return <MermaidDiagram id={id} source={source.trim()} />
}

type CodeProps = ComponentPropsWithoutRef<"code"> & { node?: HastNode }

const CodeBlock = ({ className, children, node, ...rest }: CodeProps) => {
  const language = /language-(\w+)/u.exec(className ?? "")?.[1]
  if (language === "mermaid") {
    return <MermaidBlock source={nodeText(node)} />
  }
  return (
    <code className={className} {...rest}>
      {children}
    </code>
  )
}

type PreProps = ComponentPropsWithoutRef<"pre"> & { node?: HastNode }

const isMermaidPre = (node: HastNode | undefined): boolean => {
  const first = node?.children?.[0]
  if (first?.tagName !== "code") return false
  const cls = first.properties?.className
  return Array.isArray(cls) && cls.includes("language-mermaid")
}

// Mermaid renders its own framed container, so unwrap the <pre> for it.
const Pre = ({ children, node, ...rest }: PreProps) => {
  if (isMermaidPre(node)) return <>{children}</>
  return <pre {...rest}>{children}</pre>
}

type CiteProps = ComponentPropsWithoutRef<"cite"> & { node?: HastNode }

interface CitationContextValue {
  refMap: Map<string, Reference>
  numbers: Map<string, number>
  style: CitationStyle
  crossRef: CrossRefMap
  labels: CrossRefLabels
  // Citations only resolve when the consumer supplies references (the preview).
  // Chat leaves them as plain text.
  enabled: boolean
}

// Citation state flows through context so the components map can stay a stable
// module-level constant (no per-render re-creation).
const CitationContext = createContext<CitationContextValue>({
  refMap: new Map(),
  numbers: new Map(),
  style: "ieee",
  crossRef: new Map(),
  labels: crossRefLabels("en"),
  enabled: false,
})

const CiteAdapter = ({ node, children }: CiteProps) => {
  const { refMap, numbers, style, crossRef, labels, enabled } = useContext(CitationContext)
  const keys = node?.properties?.dataCiteKeys
  if (!enabled || typeof keys !== "string" || keys === "") {
    return <>{children}</>
  }
  return (
    <Citation
      citeKeys={keys}
      crossRef={crossRef}
      labels={labels}
      numbers={numbers}
      refMap={refMap}
      style={style}
    />
  )
}

const COMPONENTS: Components = {
  img: MarkdownImage,
  pre: Pre,
  code: CodeBlock,
  cite: CiteAdapter,
}

interface MarkdownProps {
  content: string
  /** When provided, pandoc-style `[@key]` citations resolve against these. */
  references?: Reference[]
  /** Thesis citation style (csl_style); controls how citations render. */
  citationStyle?: string
  /** Thesis output language (`"en"` → English crossref labels, else Chinese). */
  language?: string
  debounceMs?: number
  className?: string
}

const FENCED_CODE = /```[\s\S]*?```/gu
const INLINE_CODE = /`[^`]*`/gu

const MarkdownBase = ({
  content,
  references,
  citationStyle,
  language,
  debounceMs = DEFAULT_DEBOUNCE,
  className,
}: MarkdownProps) => {
  const deferred = useDebouncedValue(content, debounceMs)

  const refMap = useMemo(
    () => new Map((references ?? []).map((ref) => [ref.cite_key, ref])),
    [references]
  )

  // Number resolvable bibliography citations by first appearance (CSL
  // citation-number), ignoring code spans and cross-references.
  const numbers = useMemo(() => {
    const map = new Map<string, number>()
    const prose = deferred.replace(FENCED_CODE, "").replace(INLINE_CODE, "")
    let next = 0
    for (const key of citeKeysInOrder(prose)) {
      if (!isCrossRefKey(key) && refMap.has(key) && !map.has(key)) {
        next += 1
        map.set(key, next)
      }
    }
    return map
  }, [deferred, refMap])

  const crossRef = useMemo(() => buildCrossRefMap(deferred), [deferred])
  const labels = useMemo(() => crossRefLabels(language), [language])

  // Rebuilt only when the crossref numbers or labels change, so react-markdown
  // keeps a stable plugin list across edits that don't touch crossrefs.
  const rehypePlugins = useMemo<Options["rehypePlugins"]>(
    () => [
      rehypeHeadingAttrs,
      [rehypeCrossRef, { map: crossRef, labels }],
      rehypeKatex,
      [rehypeHighlight, { ignoreMissing: true }],
      rehypeCitations,
    ],
    [crossRef, labels]
  )

  const citation = useMemo<CitationContextValue>(
    () => ({
      refMap,
      numbers,
      style: toCitationStyle(citationStyle),
      crossRef,
      labels,
      enabled: references != null,
    }),
    [refMap, numbers, citationStyle, crossRef, labels, references]
  )

  if (deferred === "") return null

  // Accept pandoc LaTeX delimiters (\[ \], \( \)) in addition to $…$.
  const source = normalizeMath(deferred)

  return (
    <CitationContext.Provider value={citation}>
      <div className={cn("markdown-content prose max-w-none dark:prose-invert", className)}>
        <ReactMarkdown
          components={COMPONENTS}
          rehypePlugins={rehypePlugins}
          remarkPlugins={REMARK_PLUGINS}
        >
          {source}
        </ReactMarkdown>
      </div>
    </CitationContext.Provider>
  )
}

// React reconciliation only patches the nodes that actually changed, so the
// preview no longer rebuilds its whole DOM subtree on every edit.
export const Markdown = memo(MarkdownBase)
