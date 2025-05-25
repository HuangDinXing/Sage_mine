"use client"

import React from "react"

import { AiChat } from "@/components/ai-chat"
import { DocxPreview } from "@/components/docx-preview"
import { MarkdownPreview } from "@/components/markdown-preview"
import type { PreviewTab } from "@/config/app-config"
import type { Thesis } from "@/models/thesis"

interface PreviewContentProps {
  activeTab: PreviewTab
  thesis: Thesis
  content: string
  onOptimizeClick: () => void
}

export const PreviewContent = React.memo<PreviewContentProps>(
  ({ activeTab, thesis, content, onOptimizeClick }) => {
    const thesisWithContent = { ...thesis, content }

    switch (activeTab) {
      case "markdown":
        return (
          <div className="h-full overflow-auto">
            <MarkdownPreview thesis={thesisWithContent} />
          </div>
        )

      case "docx":
        return (
          <div className="h-full overflow-auto">
            <DocxPreview thesis={thesisWithContent} />
          </div>
        )

      case "chat":
        return (
          <div className="h-full overflow-hidden">
            <AiChat thesis={thesisWithContent} onOptimizeClick={onOptimizeClick} />
          </div>
        )

      default:
        return null
    }
  }
)

PreviewContent.displayName = "PreviewContent"
