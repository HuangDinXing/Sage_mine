"use client"

import type { MouseEvent, ReactNode } from "react"

import { useTranslations } from "next-intl"

import type { CrossRefLabels, CrossRefMap } from "@/features/thesis-editor/lib/markdown/crossref"
import { isCrossRefKey } from "@/features/thesis-editor/lib/markdown/rehype-citations"
import type { Reference } from "@/types"

export type CitationStyle = "ieee" | "nature" | "apa-numeric"

interface CitationProps {
  /** Comma-separated cite keys carried by the rehype-citations plugin. */
  citeKeys: string
  refMap: Map<string, Reference>
  /** Appearance-order citation numbers, keyed by resolvable cite key. */
  numbers: Map<string, number>
  style: CitationStyle
  /** pandoc-crossref numbers, keyed by label (e.g. "sec:1" → 4.6). */
  crossRef: CrossRefMap
  /** Localised crossref label text for the thesis output language. */
  labels: CrossRefLabels
}

const fullLabel = (ref: Reference): string =>
  [ref.author, ref.title, ref.journal, ref.year]
    .filter((value) => value != null && String(value).trim() !== "")
    .join(". ")

// Interleave nodes with a string separator: [a, b] -> [a, sep, b].
const joinNodes = (nodes: ReactNode[], separator: string): ReactNode[] =>
  nodes.flatMap((node, index) => (index === 0 ? [node] : [separator, node]))

// Scroll the anchor target within the preview's own scroll container instead of
// letting the browser perform native fragment navigation, which would scroll the
// whole document and break the fixed editor layout.
const scrollToAnchor = (event: MouseEvent<HTMLAnchorElement>, id: string): void => {
  event.preventDefault()
  const target = document.getElementById(id)
  if (target == null) return
  const container = target.closest("[data-preview-scroll]")
  if (container instanceof HTMLElement) {
    const offset = target.getBoundingClientRect().top - container.getBoundingClientRect().top
    container.scrollTo({ top: container.scrollTop + offset, behavior: "smooth" })
  } else {
    target.scrollIntoView({ behavior: "smooth", block: "start" })
  }
}

// pandoc-crossref reference: renders the localised, numbered label (e.g.
// "fig. 3" / "第 4.6 節") as an in-preview anchor link. Falls back to the raw
// label when the target has no number (e.g. an unresolved key).
const CrossRef = ({
  id,
  crossRef,
  labels,
}: {
  id: string
  crossRef: CrossRefMap
  labels: CrossRefLabels
}) => {
  const target = crossRef.get(id)
  const text = target != null ? labels.ref[target.kind](target.number) : id
  return (
    <a
      className="text-primary no-underline hover:underline"
      href={`#${id}`}
      onClick={(event) => scrollToAnchor(event, id)}
    >
      {text}
    </a>
  )
}

interface NumericProps {
  keys: string[]
  refMap: Map<string, Reference>
  numbers: Map<string, number>
  style: CitationStyle
  notFoundLabel: string
}

// Numbered bibliography citation, rendered to match the configured CSL style:
// bracketed "[1, 3]" for ieee/apa-numeric, superscript "1,3" for nature.
const NumericCitation = ({ keys, refMap, numbers, style, notFoundLabel }: NumericProps) => {
  const resolved = keys
    .map((key) => ({ key, num: numbers.get(key), ref: refMap.get(key) }))
    .filter(
      (entry): entry is { key: string; num: number; ref: Reference | undefined } =>
        entry.num != null
    )
    .sort((a, b) => a.num - b.num)

  const missing = keys.filter((key) => !numbers.has(key))

  const numberNodes: ReactNode[] = resolved.map((entry) => (
    <span
      key={`n-${entry.key}`}
      className="cursor-help"
      title={entry.ref != null ? fullLabel(entry.ref) : undefined}
    >
      {entry.num}
    </span>
  ))
  const missingNodes: ReactNode[] = missing.map((key) => (
    <span
      key={`m-${key}`}
      className="text-destructive underline decoration-dotted"
      title={notFoundLabel}
    >
      ?
    </span>
  ))

  const isSuperscript = style === "nature"
  const parts = joinNodes([...numberNodes, ...missingNodes], isSuperscript ? "," : ", ")

  if (isSuperscript) {
    return <sup className="citation">{parts}</sup>
  }
  return <span className="citation text-primary">[{parts}]</span>
}

/**
 * Renders a pandoc-style citation group. Bibliography keys are numbered to match
 * the thesis's configured citation style; pandoc-crossref keys (sec:, fig:, …)
 * render as anchor links to the corresponding element.
 */
export const Citation = ({ citeKeys, refMap, numbers, style, crossRef, labels }: CitationProps) => {
  const t = useTranslations("thesisEditor.preview")
  const keys = citeKeys.split(",").filter(Boolean)
  if (keys.length === 0) return null

  const crossRefKeys = keys.filter(isCrossRefKey)
  const bibKeys = keys.filter((key) => !isCrossRefKey(key))

  return (
    <>
      {bibKeys.length > 0 ? (
        <NumericCitation
          keys={bibKeys}
          notFoundLabel={t("citationNotFound")}
          numbers={numbers}
          refMap={refMap}
          style={style}
        />
      ) : null}
      {crossRefKeys.map((key, index) => (
        <span key={key}>
          {index > 0 ? ", " : null}
          <CrossRef crossRef={crossRef} id={key} labels={labels} />
        </span>
      ))}
    </>
  )
}
