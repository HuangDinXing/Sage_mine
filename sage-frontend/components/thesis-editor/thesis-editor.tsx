"use client"

import { useEffect, useMemo } from "react"

import { useTranslations } from "next-intl"

import { ChatPreview } from "@/components/thesis-editor/chat/chat-preview"
import { DiffEditor } from "@/components/thesis-editor/core/diff-editor"
import { MarkdownEditor } from "@/components/thesis-editor/core/markdown-editor"
import { DocxPreview } from "@/components/thesis-editor/file/docx-preview"
import { ImageManagement } from "@/components/thesis-editor/image/image-management"
import { AnimatedContainer, MainToolbar } from "@/components/thesis-editor/layout"
import {
  AuthorsMode,
  KeywordsMode,
  ReferencesMode,
  SettingsMode,
  ThesisInfoMode,
  ThesisMetadataMode,
} from "@/components/thesis-editor/modes"
import { ThesisPreview } from "@/components/thesis-editor/preview"
import { ThesisEditorProvider, useThesisDataContext } from "@/components/thesis-editor/providers"
import { ErrorState, LoadingState } from "@/components/thesis-editor/shared"
import { ResizablePanel } from "@/components/ui/resizable"
import { useGlobalSave } from "@/hooks/use-global-save"
import { useWebSocket, WebSocketProvider } from "@/hooks/websocket/use-unified-websocket"
import { useEditorStore } from "@/store"

export const ThesisEditor = ({ thesisId }: { thesisId?: string }) => (
  <WebSocketProvider>
    <ThesisEditorProvider thesisId={thesisId}>
      <ThesisEditorContent />
    </ThesisEditorProvider>
  </WebSocketProvider>
)

function ThesisEditorContent() {
  const t = useTranslations("thesisEditor.shared")
  const { thesis, isLoading, error, handleSave } = useThesisDataContext()
  const { leftSideTab, rightSideTab } = useEditorStore()

  useGlobalSave(() => {
    handleSave()
  }, !isLoading && !!thesis)
  const leftSideItem = useMemo(() => {
    if (!thesis) {
      return null
    }

    switch (leftSideTab) {
      case "editor":
        return <MarkdownEditor />
      case "thesis-info":
        return <ThesisInfoMode />
      case "metadata":
        return <ThesisMetadataMode />
      case "authors":
        return <AuthorsMode />
      case "keywords":
        return <KeywordsMode />
      case "references":
        return <ReferencesMode />
      case "settings":
        return <SettingsMode />
      case "optimize":
        return <DiffEditor />
      case "images":
        return <ImageManagement />
      default:
        return <MarkdownEditor />
    }
  }, [leftSideTab, thesis])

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
    return <LoadingState message={t("loadingThesis")} />
  }

  if (error && !thesis) {
    return <ErrorState error={error} />
  }

  if (!thesis) {
    return <LoadingState message={t("selectThesisToEdit")} />
  }

  return (
    <>
      {thesis.id ? <WebSocketOperationsListener /> : null}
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
    </>
  )
}

// 專門處理 WebSocket operations 監聽的組件
function WebSocketOperationsListener() {
  const { triggerOptimizeView } = useEditorStore()
  const { onOperations } = useWebSocket()

  useEffect(
    () =>
      onOperations(operations => {
        // 接收到 operations 時自動切換到 optimize 模式
        triggerOptimizeView(operations)
      }),
    [onOperations, triggerOptimizeView]
  )

  return null
}
