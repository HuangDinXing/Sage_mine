"use client"

import { Markdown } from "@/features/thesis-editor/components/shared/markdown"
import type { Thesis } from "@/types"

interface ThesisPreviewProps {
  thesis: Thesis
}

export function ThesisPreview({ thesis }: ThesisPreviewProps) {
  if (thesis.content === "") return null

  return (
    <div className="h-full overflow-auto p-4" data-preview-scroll="true">
      <Markdown
        citationStyle={thesis.thesis_settings.csl_style}
        content={thesis.content}
        language={thesis.thesis_settings.language}
        references={thesis.references}
      />
    </div>
  )
}
