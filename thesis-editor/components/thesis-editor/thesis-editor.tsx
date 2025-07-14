"use client"

import { useMemo } from "react"

import { ChatPreview } from "@/components/thesis-editor/chat/chat-preview"
import { MarkdownEditor } from "@/components/thesis-editor/core/markdown-editor"
import { DocxPreview } from "@/components/thesis-editor/file/docx-preview"
import { ImageManagement } from "@/components/thesis-editor/image/image-management"
import { AnimatedContainer, MainToolbar } from "@/components/thesis-editor/layout"
import { MetadataMode } from "@/components/thesis-editor/modes"
import { OptimizeView } from "@/components/thesis-editor/optimize/optimize-view"
import { ThesisPreview } from "@/components/thesis-editor/preview"
import { ThesisEditorProvider, useThesisDataContext } from "@/components/thesis-editor/providers"
import { ErrorState, LoadingState } from "@/components/thesis-editor/shared"
import { ResizablePanel } from "@/components/ui/resizable"
import { useEditorStore } from "@/store"

export const ThesisEditor = ({ thesisId }: { thesisId?: string }) => (
  <ThesisEditorProvider thesisId={thesisId}>
    <ThesisEditorContent />
  </ThesisEditorProvider>
)

function ThesisEditorContent() {
  const { thesis, isLoading, error } = useThesisDataContext()
  const { leftSideTab, rightSideTab } = useEditorStore()

  const leftSideItem = useMemo(() => {
    switch (leftSideTab) {
      case "editor":
        return <MarkdownEditor />
      case "metadata":
        return <MetadataMode />
      case "optimize":
        return <OptimizeView />
      case "images":
        return <ImageManagement />
      default:
        return <MarkdownEditor />
    }
  }, [leftSideTab])

  const rightSideItem = useMemo(() => {
    if (!thesis) {
      return null
    }

    switch (rightSideTab) {
      case "preview":
        return <ThesisPreview thesis={thesis} />
      case "docx":
        return <DocxPreview thesis={thesis} />
      case "chat":
        return <ChatPreview thesis={thesis} />
      default:
        return <ThesisPreview thesis={thesis} />
    }
  }, [rightSideTab, thesis])

  if (isLoading && !thesis) {
    return <LoadingState message="Loading thesis..." />
  }

  if (error && !thesis) {
    return <ErrorState error={error} />
  }

  if (!thesis) {
    return <LoadingState message="Please select a thesis to edit" />
  }

  return (
    <div className="flex h-full flex-col">
      <MainToolbar />

      <ResizablePanel className="relative flex-1 overflow-hidden">
        <AnimatedContainer animationKey={leftSideTab} className="h-full">
          {leftSideItem}
        </AnimatedContainer>

        <AnimatedContainer animationKey={rightSideTab} className="h-full">
          {rightSideItem}
        </AnimatedContainer>
      </ResizablePanel>
    </div>
  )
}
