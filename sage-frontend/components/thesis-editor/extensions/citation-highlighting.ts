import { Decoration, EditorView, ViewPlugin } from "@uiw/react-codemirror"

import type { DecorationSet, ViewUpdate } from "@uiw/react-codemirror"

const citationMark = Decoration.mark({ class: "cm-citation" })
const refLabelMark = Decoration.mark({ class: "cm-ref-label" })
const crossRefMark = Decoration.mark({ class: "cm-cross-ref" })

const CITATION_PATTERN = /\[@[^\]]+\]/g
const REF_LABEL_PATTERN = /\{#(?:fig|tbl):[^}]+\}/g
const CROSS_REF_PATTERN = /@(?:fig|tbl):[^\s,;)\]]+/g

function buildDecorations(view: EditorView): DecorationSet {
  const decorations: ReturnType<typeof citationMark.range>[] = []

  for (const { from, to } of view.visibleRanges) {
    const text = view.state.doc.sliceString(from, to)

    let match: RegExpExecArray | null

    CITATION_PATTERN.lastIndex = 0
    while ((match = CITATION_PATTERN.exec(text)) !== null) {
      const start = from + match.index
      const end = start + match[0].length
      decorations.push(citationMark.range(start, end))
    }

    REF_LABEL_PATTERN.lastIndex = 0
    while ((match = REF_LABEL_PATTERN.exec(text)) !== null) {
      const start = from + match.index
      const end = start + match[0].length
      decorations.push(refLabelMark.range(start, end))
    }

    CROSS_REF_PATTERN.lastIndex = 0
    while ((match = CROSS_REF_PATTERN.exec(text)) !== null) {
      const start = from + match.index
      const end = start + match[0].length
      decorations.push(crossRefMark.range(start, end))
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
