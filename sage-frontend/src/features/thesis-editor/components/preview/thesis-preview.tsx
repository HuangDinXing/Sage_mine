"use client"

import { Markdown } from "@/features/thesis-editor/components/shared/markdown"
import { useDebouncedValue } from "@/hooks/use-debounced-value"
import type { Thesis } from "@/types"

interface ThesisPreviewProps {
  thesis: Thesis
}

// How long to wait after the last edit before re-rendering the preview.
const PREVIEW_DEBOUNCE = 300

export function ThesisPreview({ thesis }: ThesisPreviewProps) {
  // Debounce above the memoized <Markdown> boundary: the preview wrapper still
  // re-renders per keystroke (new thesis identity), but the debounced content
  // and the preserved references/settings identities keep Markdown's props
  // stable between edits, so its (expensive) output tree only reconciles once
  // typing pauses instead of on every keystroke.
  const content = useDebouncedValue(thesis.content, PREVIEW_DEBOUNCE)

  if (content === "") return null

  return (
    <div className="h-full overflow-auto p-4" data-preview-scroll="true">
      <Markdown
        citationStyle={thesis.thesis_settings.csl_style}
        content={content}
        debounceMs={0}
        language={thesis.thesis_settings.language}
        references={thesis.references}
      />
    </div>
  )
}
