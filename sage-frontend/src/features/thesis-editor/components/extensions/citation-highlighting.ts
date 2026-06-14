import { Decoration, EditorView, ViewPlugin } from "@uiw/react-codemirror"

import type { DecorationSet, ViewUpdate } from "@uiw/react-codemirror"

const citationMark = Decoration.mark({ class: "cm-citation" })
const refLabelMark = Decoration.mark({ class: "cm-ref-label" })
const crossRefMark = Decoration.mark({ class: "cm-cross-ref" })

const CITATION_PATTERN = /\[@[^\]]+\]/gu
const REF_LABEL_PATTERN = /\{#(?:fig|tbl):[^}]+\}/gu
const CROSS_REF_PATTERN = /@(?:fig|tbl):[^\s,;)\]]+/gu

interface PatternSpec {
  pattern: RegExp
  mark: Decoration
}

const PATTERN_SPECS: PatternSpec[] = [
  { pattern: CITATION_PATTERN, mark: citationMark },
  { pattern: REF_LABEL_PATTERN, mark: refLabelMark },
  { pattern: CROSS_REF_PATTERN, mark: crossRefMark },
]

const collectMatches = (
  text: string,
  offset: number,
  spec: PatternSpec
): ReturnType<typeof citationMark.range>[] => {
  const { pattern, mark } = spec
  pattern.lastIndex = 0
  const ranges: ReturnType<typeof citationMark.range>[] = []
  let match: RegExpExecArray | null
  while ((match = pattern.exec(text)) !== null) {
    const start = offset + match.index
    ranges.push(mark.range(start, start + match[0].length))
  }
  return ranges
}

function buildDecorations(view: EditorView): DecorationSet {
  const decorations: ReturnType<typeof citationMark.range>[] = []

  for (const { from, to } of view.visibleRanges) {
    const text = view.state.doc.sliceString(from, to)
    for (const spec of PATTERN_SPECS) {
      decorations.push(...collectMatches(text, from, spec))
    }
  }

  decorations.sort((a, b) => a.from - b.from)

  return Decoration.set(decorations)
}

const citationHighlightPlugin = ViewPlugin.fromClass(
  class {
    decorations: DecorationSet

    constructor(view: EditorView) {
      this.decorations = buildDecorations(view)
    }

    update(update: ViewUpdate) {
      if (update.docChanged || update.viewportChanged) {
        this.decorations = buildDecorations(update.view)
      }
    }
  },
  {
    decorations: (v) => v.decorations,
  }
)

const citationHighlightTheme = EditorView.baseTheme({
  ".cm-citation": {
    backgroundColor: "rgba(59, 130, 246, 0.15)",
    borderRadius: "2px",
    padding: "0 1px",
  },
  ".cm-ref-label": {
    backgroundColor: "rgba(34, 197, 94, 0.15)",
    borderRadius: "2px",
    padding: "0 1px",
  },
  ".cm-cross-ref": {
    backgroundColor: "rgba(168, 85, 247, 0.15)",
    borderRadius: "2px",
    padding: "0 1px",
  },
})

export const citationHighlighting = [citationHighlightPlugin, citationHighlightTheme]
